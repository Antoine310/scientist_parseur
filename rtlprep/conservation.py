"""Orthogonal RQ1 counts on an immutable occurrence denominator."""
from collections import Counter

from .completeness import STATUSES

AXES = {"representation": STATUSES,
        "fields": ("match", "mismatch", "unassessed"),
        "source_line": ("verified", "unavailable", "unassessed"),
        "mcp_line": ("verified", "unavailable", "unassessed")}


def summarize(rows):
    seen, groups = set(), {}
    for row in rows:
        key = row["id"]
        if key in seen:
            raise ValueError("duplicate reference")
        seen.add(key)
        group = groups.setdefault(row["family"], {axis: Counter(dict.fromkeys(states, 0))
                                                   for axis, states in AXES.items()})
        for axis, states in AXES.items():
            value = row[axis] if axis == "representation" else row.get(axis, "unassessed")
            if value not in states:
                raise ValueError("invalid conservation state")
            group[axis][value] += 1
    return groups


def reference(ast, report, root):
    """Repeat the independent v1 census, checking the complete opened-file set."""
    from pathlib import Path
    from .census_query import file_sha
    from .completeness_delta import snapshot
    from .completeness_reference import digest, inventory

    rows = snapshot(report)
    cfg = report["configuration"]
    root = root.resolve()
    opened = cfg["opened_files_sha256"]
    if not opened or not set(cfg["declared_sources"]) <= opened.keys():
        raise ValueError("unbound source set")
    for filename, sha in opened.items():
        path = (root / filename).resolve()
        if not path.is_relative_to(root) or file_sha(path) != sha:
            raise ValueError("source mismatch")

    def normalize(name):
        return Path(name).resolve().relative_to(root).as_posix()

    sites, _, unmapped, opaque = inventory(ast, cfg["top"], report["configuration_id"], normalize)
    if (opaque or digest(sites) != report["reference_population_sha256"]
            or unmapped != report["unmapped_ast_kinds"] or len(rows) != len(sites)):
        raise ValueError("reference mismatch")
    return dict(configuration_id=report["configuration_id"], ast_sha256=report["ast_sha256"],
                population=digest(sites), unmapped=unmapped, opened=opened, items=sites)


def compare_fields(ast, report, index, graph, result):
    """Check selected scalar fields, not behavioral equivalence or complete RHS."""
    from .capture_omissions import at
    from .completeness_delta import snapshot
    from .instance_identity import instance_catalog
    from .symbols import SignalResolver

    rows = snapshot(report)
    owners = instance_catalog(ast)
    resolver = SignalResolver(ast, index)
    views = {"index": index, "graph": graph}
    for item in result["items"]:
        row = rows[item["id"]]
        item.update(representation=row["representation"], locators=row["locators"])
        if row["representation"] != "represented" or len(row["locators"]) != 1:
            continue
        loc, = row["locators"]
        obj = at(views[loc["view"]], loc["pointer"])
        node = at(ast, row["ast_path"])
        owner = owners[id(at(ast, row["instance_ast_path"]))][0]
        family = row["family"]
        if family in ("net", "variable"):
            expected = dict(name=node["name"], type=node["type"], kind=node["kind"], instance_path=owner)
        elif family == "port":
            expected = dict(name=node["name"], type=node["type"], direction=node["direction"])
        elif family == "instance":
            expected = dict(name=node["name"], path=owner)
        elif family == "assignment":
            base = node["left"]
            while base["kind"] in ("RangeSelect", "ElementSelect"):
                base = base["value"]
            target = resolver.resolve_exact(owner, base)
            if not target:
                continue
            expected = dict(target=target)
        else:
            continue
        source = obj.get("source") or {}
        checks = {k: obj.get(k) == v for k, v in expected.items()}
        for k in ("file", "line"):
            value = node.get("source_"+k+"_start", node.get("source_"+k))
            checks["source_"+k] = value is not None and source.get(k) == value
        item.update(checks=checks, fields="match" if all(checks.values()) else "mismatch")


def inverse(items, index, graph):
    """Check one-to-one binding for signal, instance, port and expression rows only."""
    expected = {("index", f"/signals/{i}") for i in range(len(index["signals"]))}
    for i, instance in enumerate(index["instances"]):
        expected.add(("index", f"/instances/{i}"))
        expected.update(("index", f"/instances/{i}/ports/{j}") for j in range(len(instance["ports"])))
    expected.update(("graph", f"/expressions/items/{i}") for i in range(len(graph["expressions"]["items"])))
    links = Counter((loc["view"], loc["pointer"]) for r in items
                    if r["family"] in ("assignment", "variable", "net", "port", "instance")
                    for loc in r["locators"])
    return dict(unbound=sorted(expected-links.keys()), unexpected=sorted(links.keys()-expected),
                reused=sorted(k for k, count in links.items() if count > 1),
                omissions=[r["id"] for r in items if r["representation"] == "omitted"],
                partial=[r["id"] for r in items if r["representation"] == "partial"])


def family_table(results):
    """Flat records for machine and human review. Access uses the active denominator."""
    table, configurations = [], set()
    for result in results:
        config = result["configuration_id"]
        if config in configurations:
            raise ValueError("duplicate configuration")
        configurations.add(config)
        groups = summarize(result["items"])
        for family, counts in sorted(groups.items()):
            baseline = counts["representation"]
            total = sum(baseline.values())
            active = total - baseline["outside_scope"]
            entry = dict(configuration_id=config, population=result["population"], family=family,
                         observed=total, in_scope=active, **baseline)
            for axis, states in counts.items():
                if axis == "representation":
                    continue
                for state, value in states.items():
                    entry[axis+"_"+state] = value - (baseline["outside_scope"] if state == "unassessed" else 0)
            table.append(entry)
        if any(x["outside_reason"] and any(x.get(k, "unassessed") != "unassessed"
               for k in ("fields", "source_line", "mcp_line")) for x in result["items"]):
            raise ValueError("assessment outside scope")
    return table
