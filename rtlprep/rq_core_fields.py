"""Audit unassessed occurrences against assignment views, retaining refusals."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from .capture_omissions import at
from .completeness_delta import snapshot
from .instance_identity import instance_catalog
from .rq_cases import arm_for
from .rq_control import combined, descendants, processes
from .rq_expressions import compare_tree
from .rq_population import partition, reconcile
from .rq_unchecked import CONTEXTS, context
from .symbols import SignalResolver


def source_lines(root, manifest):
    root = Path(root).resolve()
    lines = {}
    for name, expected in manifest.items():
        path = (root / name).resolve()
        if not path.is_relative_to(root):
            raise ValueError("foreign source")
        data = path.read_bytes()
        if sha256(data).hexdigest() != expected:
            raise ValueError("source digest mismatch")
        lines[name] = data.splitlines()
    return lines


def anchor(line_map, source):
    if not source or source["file"] not in line_map:
        return None
    lines = line_map[source["file"]]
    n = source["line"]
    if type(n) is not int or not 1 <= n <= len(lines):
        return None
    return sha256(lines[n-1]).hexdigest()


def audit(ast, report, index, graph, root):
    rows = snapshot(report)
    result = partition(report)
    items = result["items"]
    sources = source_lines(root, report["configuration"]["opened_files_sha256"])
    anchors = {r["ast_path"]: (k, r["family"]) for k, r in rows.items()
               if r["family"] in CONTEXTS and not r["outside_reason"]}
    selected = {id(at(ast, rows[k]["ast_path"])): k for k in items}
    owners, resolver = instance_catalog(ast), SignalResolver(ast, index)
    processes(ast, report, index, graph, result)
    copies = defaultdict(list)
    bound, refused = {}, {}

    def tree(node, dst, pointer, write, resolve):
        def record(src, path, status):
            key = selected.get(id(src))
            if key:
                copies[key].append(dict(write=write, pointer=path, status=status))
        return compare_tree(node, dst, resolve, record, pointer)

    for k, row in rows.items():
        if row["family"] != "assignment" or row["outside_reason"]:
            continue
        node = at(ast, row["ast_path"])
        locs = row["locators"]
        if len(locs) != 1 or locs[0]["view"] != "graph" or not locs[0]["pointer"].startswith("/expressions/items/"):
            refused[k] = "no_expression_root"
            continue
        base = locs[0]["pointer"]
        obj = at(graph, base)
        owner = owners[id(at(ast, row["instance_ast_path"]))][0]

        def resolve(value, instance=owner):
            return resolver.resolve_exact(instance, value)

        lhs = node["left"]
        while lhs["kind"] in ("ElementSelect", "RangeSelect"):
            lhs = lhs["value"]
        target = resolve(lhs)
        if not target:
            refused[k] = "unresolved_" + lhs["kind"]
            continue
        if target != obj["target"] or obj["source"] != dict(file=node["source_file_start"],
                                                          line=node["source_line_start"]):
            raise ValueError("assignment identity mismatch")
        bound[k] = base, obj, resolve
        for field, projected in (("right", "expression"), ("left", "target_access")):
            if projected in obj:
                tree(node[field], obj[projected], base + "/" + projected, k, resolve)

    expected = Counter()
    for key, writes in descendants(rows).items():
        if key not in items or rows[key]["family"] not in ("conditional", "case"):
            continue
        path = rows[key]["ast_path"]
        control = at(ast, path)
        for k, slot in writes:
            relative = rows[k]["ast_path"][len(path)+1:]
            if control["kind"] == "Case":
                arm, labels = arm_for(control, relative)
                tests = [("selector", control["expr"])] + [(f"labels/{i}", t) for i, t in enumerate(labels)]
                branch = "default" if arm == "default" else "item"
            else:
                branch = {"ifTrue": "then", "ifFalse": "else"}.get(relative.split("/")[0])
                tests = [("expression", control["conditions"][0]["expr"])] if len(control["conditions"]) == 1 else []
            expected[key] += 1
            for _, test in tests:
                stack = [test]
                while stack:
                    child = stack.pop()
                    if id(child) in selected:
                        expected[selected[id(child)]] += 1
                    if isinstance(child, dict):
                        stack.extend(child.values())
                    elif isinstance(child, list):
                        stack.extend(child)
            if k not in bound or not tests or not branch:
                continue
            base, obj, resolve = bound[k]
            guards = obj.get("guards", [])
            if not 0 <= slot < len(guards) or guards[slot]["kind"] == "unsupported_guard":
                continue
            guard = guards[slot]
            pointer = base + f"/guards/{slot}"
            case = control["kind"] == "Case"
            detail = {}
            if (guard["kind"] != ("case" if case else "if") or guard.get("branch") != branch or
                    (case and guard.get("comparison") != control["condition"])):
                state = "mismatch"
            else:
                if case and len(guard["labels"]) != len(labels):
                    detail = dict(expected_labels=len(labels), observed_labels=len(guard["labels"]))
                    tests = tests[:1 + len(guard["labels"])]
                state = combined([tree(test, at(guard, "/" + suffix), pointer + "/" + suffix, k, resolve)
                                  for suffix, test in tests])
                if detail:
                    detail["common_fields"] = state
                    state = "mismatch"
            copies[key].append(dict(write=k, pointer=pointer, status=state, **detail))

    totals = defaultdict(Counter)
    for k, item in items.items():
        row = rows[k]
        item["line_sha256"] = anchor(sources, row["source"])
        item["context"] = context(row["ast_path"], anchors)
        if k in copies:
            records = copies[k]
            item["copies"] = records
            item["expected"] = expected.get(k, 1)
            if len(records) > item["expected"] or len({v["write"] for v in records}) != len(records):
                raise ValueError("duplicate observation")
            states = [v["status"] for v in records]
            if len(records) < item["expected"]:
                states.append("partial")
            item["status"] = combined(states)
        if item["status"] == "unchecked":
            ctx = item["context"]
            item["reason"] = refused.get(ctx["id"] if ctx else None, "no_comparable_field")
        totals[item["family"]][item["status"]] += 1
    reconcile(report, result)
    return dict(result, totals=dict(totals), refused_roots=refused)
