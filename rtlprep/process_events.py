"""Qualify direct event headers for physical sites in a v1 signal view."""
from collections import defaultdict
from functools import lru_cache

from .completeness_reference import digest
from .native_ledger import require
from .raw_anchors import lex, source_bytes
from .signal_context import SCHEMA, TIMED


def header(tokens, children):
    """Match the whole simple edge list, including positions in the process."""
    if tokens[1:3] != ["@", "("] or not children:
        return None
    edges = []
    pos = 3
    for event, start, end, kind in children:
        if edges:
            if tokens[pos:pos+1] not in ([","], ["or"]):
                return None
            pos += 1
        word = {"PosEdge": "posedge", "NegEdge": "negedge"}.get(event["edge"])
        if not word or kind != "Identifier" or end != start+1:
            return None
        require(start == pos and tokens[pos] == word, "event coordinate or edge")
        edges.append([word, tokens[end], event["slot"]])
        pos += 2
    if tokens[pos:pos+1] != [")"] or set(tokens[pos+1:]) & {
            "@", "@@", "#", "##", "wait", "fork", "join", "forever"}:
        return None
    return edges


def build(root, view, processes, *, legacy_pairs_only=False):
    require(view["schema"] == SCHEMA and processes["schema"] == "native_process_spans_v1",
            "schema mismatch")
    require(all(view[k] == processes[k] for k in ("population_sha256", "configuration_id")),
            "population mismatch")

    @lru_cache(maxsize=16)
    def stream(i):
        require(type(i) is int and 0 <= i < len(view["files"]), "file index")
        name = view["files"][i]
        tokens, diag = lex(source_bytes(root, name, view["checksums"][name]))
        require(not diag, "lexical diagnostics")
        return {key: j for j, key in enumerate(tokens)}, list(tokens.values())

    def context(proc, children):
        result = dict(owner=proc["slot"])
        if proc["status"] != "matched":
            return dict(result, status="unresolved_process", reason=proc["status"])
        kind = proc["procedure"]
        result.update(procedure=kind, span=proc["span"])
        i = proc["span"][0][0]
        index, tokens = stream(i)

        def bounds(row):
            a, b = row["span"]
            require(a[0] == b[0] == i, "file mismatch")
            left, right = index[tuple(a[1:])], index[tuple(b[1:])]
            text = [t[2] for t in tokens[left:right+1]]
            require(len(text) == row["tokens"] and digest(text) == row["tokens_sha256"], "token drift")
            return left, right, text

        start, _, words = bounds(proc)
        if kind == "AlwaysComb":
            require(words[0] == "always_comb", "procedure mismatch")
            return dict(result, status="always_comb")
        if kind not in ("Always", "AlwaysFF"):
            return dict(result, status="other_process")
        require(words[0] == ("always" if kind == "Always" else "always_ff"), "procedure mismatch")
        events = []
        for child in children:
            if child["status"] != "matched" or "edge" not in child:
                return dict(result, status="unresolved_event", reason=child["status"])
            a, b, control = bounds(child)
            # A standalone Slang event can span the entire initial @(edge id).
            # Keep the full receipt authenticated before projecting its inner pair.
            if (not legacy_pairs_only and len(children) == 1 and a == start+1
                    and len(control) == 5 and control[:2] == ["@", "("] and control[-1] == ")"
                    and control[2] in ("posedge", "negedge")):
                a, b = a+2, b-1
            events.append((child, a-start, b-start, tokens[b][1]))
        edges = header(words, events)
        if not edges:
            return dict(result, status="unsupported_control")
        return dict(result, status="edge_control", events=edges)

    facts = {}
    for path, sites in view["facts"].items():
        rows = processes["items"].get(path, [])
        items = {r["slot"]: r for r in rows}
        relations = processes["relations"][path]
        owners = dict(relations)
        require(len(items) == len(rows) and len(owners) == len(relations), "duplicate slot")
        children = defaultdict(list)
        for slot, owner in relations:
            if slot in items:
                children[owner].append(items[slot])
        cache = {}
        facts[path] = {}
        for key, site in sites.items():
            require(site["instance"] == path and site["slot"] == int(key) and
                    int(key) in owners and int(key) not in items, "assignment identity")
            owner = owners[int(key)]
            if owner is None:
                info = dict(status="no_process_receipt")
            else:
                require(owner in items and owner not in owners, "owner identity")
                if owner not in cache:
                    cache[owner] = context(items[owner], children[owner])
                info = cache[owner]
                if "span" in info:
                    a, b = info["span"]
                    x, y = site["span"]
                    require(a[0] == x[0] == y[0] == b[0] and a <= x <= y <= b, "site outside process")
                if info["status"] == "edge_control" and site["operator"] == "<=":
                    index, tokens = stream(x[0])
                    begin, end = index[tuple(x[1:])], index[tuple(y[1:])]
                    require([t[2] for t in tokens[begin:end+1]] ==
                            site["lhs"] + ["<="] + site["rhs"], "NBA token drift")
                    info = dict(info, status="edge_nba_if_reached")
            facts[path][key] = dict(site, timing=info)
    return dict(view, schema=TIMED, facts=facts)
