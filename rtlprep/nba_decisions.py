"""Whole-process, target-projected paths for simple event-controlled NBAs."""
from collections import defaultdict
from functools import lru_cache

from .native_ledger import require
from .native_spans import Refused, require as accept
from .raw_anchors import lex, source_bytes
from .signal_context import DECISIONS, TIMED


def parse(tokens, writes):
    """Consume the entire sequential body. Assignments must have physical receipts."""
    words = [x[1] for x in tokens]
    tests, seen = {}, {}
    accept(words[:3] in (["always_ff", "@", "("], ["always", "@", "("]), "header")
    pos = words.index(")") + 1

    def take():
        nonlocal pos
        accept(pos < len(words), "incomplete")
        pos += 1
        return words[pos-1]

    def statement(depth):
        nonlocal pos
        accept(depth <= 48, "depth")
        start = pos
        word = take()
        if word == "begin":
            if words[pos:pos+1] == [":"]:
                take()
                take()
            block = []
            while words[pos:pos+1] != ["end"]:
                block.extend(statement(depth+1))
            take()
            return block
        if word == "if":
            accept(take() == "(", "condition")
            level = 1
            while level:
                part = take()
                accept(part not in (";", "++", "--", "=", "matches", "&&&"), "predicate")
                level += (part == "(") - (part == ")")
            key = len(tests)
            tests[key] = dict(at=tokens[start][0], predicate=words[start+2:pos-1])
            yes, no = statement(depth+1), []
            if words[pos:pos+1] == ["else"]:
                take()
                no = statement(depth+1)
            return [(key, yes, no)]
        site = writes.get(tuple(tokens[start][0]))
        accept(site is not None, "unsupported_statement")
        accept(site["operator"] == "<=", "other_operator")
        lhs = site["lhs"]
        accept(len(lhs) == 1 or (len(lhs) == 4 and lhs[1] == "[" and lhs[2].isdigit()
                                and lhs[3] == "]") or
               (len(lhs) == 6 and lhs[1] == "[" and lhs[2].isdigit() and lhs[3] == ":"
                and lhs[4].isdigit() and lhs[5] == "]"), "complex_target")
        accept(tokens[start][2] == "Identifier", "target_kind")
        actual = lhs + ["<="] + site["rhs"]
        pos = start + len(actual)
        require(words[start:pos] == actual and tokens[pos-1][0] == site["span"][1], "receipt drift")
        accept(take() == ";", "statement_end")
        seen[site["slot"]] = site
        return [site["slot"]]

    body = statement(0)
    accept(pos == len(words) and len(seen) == len(writes), "incomplete_body")
    return body, tests, seen


def project(parsed, target):
    body, tests, sites = parsed
    selected = {i: w for i, w in sites.items() if w["lhs"][0] == target}
    accept(selected and all(len(w["lhs"]) == 1 for w in selected.values()), "partial_target")
    used = set()

    def paths(block):
        result = [([], [])]
        for node in block:
            if isinstance(node, int):
                if node in selected:
                    result = [(g, seq+[node]) for g, seq in result]
                continue
            key, yes, no = node
            left, right = paths(yes), paths(no)
            if left == right == [([], [])]:
                continue
            used.add(key)
            accept(len(result)*(len(left)+len(right)) <= 128, "path_budget")
            result = [(g+[[key, side]]+h, seq+other) for g, seq in result
                      for side, arm in (("yes", left), ("no", right)) for h, other in arm]
        return result

    routes = [dict(arms=g, ordered=seq, last=seq[-1] if seq else None) for g, seq in paths(body)]
    return dict(status="local_paths", target=target, tests={str(k): tests[k] for k in sorted(used)},
                writes={str(i): dict(span=w["span"], rhs=w["rhs"]) for i, w in selected.items()},
                paths=routes)


def build(root, view, processes, delivery):
    require(view["schema"] == TIMED and processes["schema"] == "native_process_spans_v1"
            and delivery["schema"] == "native_delivery_v1", "schema")
    require(all(view[k] == r[k] for k in ("configuration_id", "population_sha256")
                for r in (processes, delivery)), "population")
    require(all(view[k] == delivery[k] for k in ("files", "checksums")), "source table")
    writes = defaultdict(dict)
    for w in delivery["items"]:
        if w["family"] == "assignment":
            group = writes[w["instance"]]
            require(w["slot"] not in group, "duplicate assignment")
            group[w["slot"]] = w

    @lru_cache(maxsize=12)
    def physical(i):
        name = view["files"][i]
        tokens, diag = lex(source_bytes(root, name, view["checksums"][name]))
        require(not diag, "lexer diagnostics")
        return ({loc: j for j, loc in enumerate(tokens)},
                [([i, *loc], text, kind) for loc, (_, kind, text) in tokens.items()])

    result = {}
    for path, facts in view["facts"].items():
        candidates = [w for w in facts.values() if w["timing"]["status"] == "edge_nba_if_reached"]
        if not candidates:
            continue
        owners = dict(processes["relations"][path])
        require(len(owners) == len(processes["relations"][path]), "duplicate relation")
        records = {r["slot"]: r for r in processes["items"][path]}
        table = result[path] = {}
        cache = {}
        for site in candidates:
            slot, info = site["slot"], site["timing"]
            owner = info["owner"]
            require(owners[slot] == owner and records[owner]["span"] == info["span"]
                    and all(site[k] == v for k, v in writes[path][slot].items()), "site drift")
            try:
                accept(len(site["lhs"]) == 1, "partial_target")
                if owner not in cache:
                    a, b = info["span"]
                    index, tokens = physical(a[0])
                    children = [writes[path][j] for j, p in owners.items() if p == owner and j in writes[path]]
                    accept(all(w["status"] == "physical" for w in children), "nonphysical_write")
                    by_pos = {tuple(w["span"][0]): w for w in children}
                    accept(len(by_pos) == len(children), "duplicate_position")
                    cache[owner] = parse(tokens[index[tuple(a[1:])]:index[tuple(b[1:])]+1], by_pos)
                decision = project(cache[owner], site["lhs"][0])
                require(str(slot) in decision["writes"], "lost site")
            except Refused as exc:
                decision = dict(status="refused", reason=str(exc))
            table[str(slot)] = decision
    return dict(view, schema=DECISIONS, decisions=result)
