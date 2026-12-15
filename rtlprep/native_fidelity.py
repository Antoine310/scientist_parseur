"""Reconcile native contracts and union their physical token footprints."""
from collections import Counter, defaultdict

from .completeness_reference import digest
from .native_ledger import require
from .raw_anchors import lex, source_bytes

SCOPES = {
    "operators": ("binary_operator", "unary_operator"),
    "writes": ("assignment",),
    "branches": ("conditional", "conditional_operator", "case"),
    "processes": ("process", "signal_event", "implicit_event"),
}


def footprint(root, ref, anchors, spans, hits):
    totals = Counter()
    files = []
    for i, name in enumerate(ref["files"]):
        raw = source_bytes(root, name, ref["configuration"]["files"][name])
        tokens, diagnostics = lex(raw)
        prior = anchors["files"][i]
        require(not diagnostics and digest(list(tokens.items())) == prior["tokens_sha256"], "raw identity")
        index = {loc: j for j, loc in enumerate(tokens)}
        words = [token[2] for token in tokens.values()]
        covered = set()
        for row in spans.get(i, []):
            if "span" in row:
                start, end = row["span"]
                require(start[0] == end[0] == i, "cross-file span")
                a, b = index[tuple(start[1:])], index[tuple(end[1:])]
                require(0 < b-a+1 == row["tokens"] and digest(words[a:b+1]) == row["tokens_sha256"],
                        "span integrity")
                covered.update(range(a, b+1))
            else:
                j = index[tuple(row["location"][1:])]
                require(row["token"] == words[j], "operator integrity")
                covered.add(j)
        overlap = len(covered.intersection(index[loc] for loc in hits[i]))
        totals["also_anchored"] += overlap
        files.append(dict(also_anchored=overlap, tokens=len(tokens), covered=len(covered), indices_sha256=digest(sorted(covered))))
        totals["tokens"] += len(tokens)
        totals["covered"] += len(covered)
    return files, totals


def reconcile(root, ref, ledger, anchors, **views):
    require(views.keys() == SCOPES.keys(), "missing evidence")
    ids = {k: ref[k] for k in ("configuration_id", "population_sha256")}
    require(digest(ref["instances"]) == ids["population_sha256"] and
            digest(ref["configuration"]) == ids["configuration_id"] and
            ref["files"] == sorted(ref["configuration"]["files"]), "reference identity")
    reports = dict(ledger=ledger, anchors=anchors, **views)
    require(all(all(report[k] == v for k, v in ids.items()) for report in reports.values()), "foreign evidence")
    groups, spans, hits = defaultdict(list), defaultdict(list), defaultdict(set)
    for path, block in sorted(ref["instances"].items()):
        for slot, (family, _, loc) in enumerate(block["sites"]):
            if loc:
                hits[loc[0]].add(tuple(loc[1:]))
            if family in ledger["families"] and "outside_two_contracts" in ledger["families"][family]:
                groups[family].append((path, slot))
    counts = {}
    for family, keys in groups.items():
        prior = ledger["families"][family]["outside_two_contracts"]
        require(prior == dict(count=len(keys), slots_sha256=digest(keys)), "ledger mismatch")
    require(sum(map(len, groups.values())) + sum(ref["families"][k] for k in
            ("connection", "conversion", "element_select", "range_select")) == ref["total"] == ledger["total"],
            "population mismatch")
    remaining = set(groups)
    for view, families in SCOPES.items():
        pending = {key: family for family in families for key in groups.get(family, [])}
        for path, rows in views[view]["items"].items():
            for row in rows:
                key = path, row["slot"]
                require(key in pending, "foreign or duplicate ordinal")
                family = pending.pop(key)
                counts.setdefault(family, Counter())[row["status"]] += 1
                if row["status"] == "matched":
                    loc = row["location"] if view == "operators" else row["span"][0]
                    require(0 <= loc[0] < len(ref["files"]), "file index")
                    spans[loc[0]].append(row)
        require(not pending, "missing ordinal")
        remaining.difference_update(families)
    files, totals = footprint(root, ref, anchors, spans, hits)
    for i, data in enumerate(files):
        require(len(hits[i]) == anchors["files"][i]["pointed"], "anchor mismatch")
    require(totals["tokens"] == anchors["totals"]["tokens"], "physical population")
    return dict(schema="native_fidelity_v1", **ids, families=counts, files=files, physical=totals,
                other_families={k: len(groups[k]) for k in sorted(remaining)},
                inputs={k: digest(v) for k, v in reports.items()})
