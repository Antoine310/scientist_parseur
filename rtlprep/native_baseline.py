"""Per-family measurements with distinct evidence levels, never a global score."""
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP

from .completeness_reference import digest
from .native_identifiers import FAMILIES as IDENTIFIERS
from .native_constructs import FAMILIES as CONSTRUCTS
from .native_ledger import require

BASE = {"connection", "conversion", "element_select", "range_select"}


def percent(count, total):
    require(type(count) is int and type(total) is int and 0 <= count <= total and total > 0, "invalid ratio")
    return str((Decimal(count)*100/total).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def indexed(view):
    rows = {}
    for path, group in view["items"].items():
        for row in group:
            slot = row["slot"]
            require(type(slot) is int and (path, slot) not in rows, "duplicate ordinal")
            rows[path, slot] = row
    return rows


def baseline(census, ledger, fidelity, identifiers, constructs, processes, macro):
    ids = {k: census[k] for k in ("configuration_id", "population_sha256")}
    require(digest(census["instances"]) == ids["population_sha256"] and
            digest(census["configuration"]) == ids["configuration_id"], "changed census")
    reports = dict(ledger=ledger, fidelity=fidelity, identifiers=identifiers,
                   constructs=constructs, processes=processes, macro=macro)
    require(all(all(r[k] == v for k, v in ids.items()) for r in reports.values()), "foreign configuration")
    for key in ("ledger", "processes"):
        require(digest(reports[key]) == fidelity["inputs"][key], "changed fidelity input")
    sites = defaultdict(list)
    for path, block in sorted(census["instances"].items()):
        for slot, (family, _, _) in enumerate(block["sites"]):
            sites[family].append((path, slot))
    sizes = {f: len(keys) for f, keys in sites.items()}
    require(sizes == census["families"] and sum(sizes.values()) == ledger["total"] == census["total"],
            "population totals")
    old, remaining = set(fidelity["families"]), set(fidelity["other_families"])
    require(not (BASE & old or BASE & remaining or old & remaining) and
            BASE | old | remaining == sites.keys(), "family overlap or omission")
    counts = {k: Counter(v) for k, v in fidelity["families"].items()}
    for family in BASE:
        counts[family] = Counter({s: r["count"] for s, r in ledger["families"][family].items()})
    for f in old | remaining:
        group = ledger["families"][f]["outside_two_contracts"]
        require(group["slots_sha256"] == digest(sites[f]) and group["count"] == sizes[f], "ordinal identity")
    for view, families in ((identifiers, IDENTIFIERS), (constructs, CONSTRUCTS)):
        rows = indexed(view)
        require(rows.keys() == {k for f in remaining.intersection(families) for k in sites[f]}, "ordinal partition")
        for f in remaining.intersection(families):
            require(sizes[f] == fidelity["other_families"][f] and f not in counts, "changed denominator")
            counts[f] = Counter(rows[k]["status"] for k in sites[f])
    params = {(p, r["parameter"]) for p, rows in constructs["links"].items() for r in rows}
    require(len(params) == sum(map(len, constructs["links"].values())) and
            params == {k for k, r in indexed(identifiers).items() if r["status"] == "implicit_parameter"},
            "implicit parameter partition")
    prior = indexed(processes)
    delta = indexed(macro)
    require(delta.keys() == {k for k, r in prior.items() if r["status"] != "matched"}, "temporal partition")
    for f in ("process", "signal_event", "implicit_event"):
        if f not in sites:
            continue
        require(Counter(prior[k]["status"] for k in sites[f]) == counts[f], "process counts")
        for key in sites[f]:
            if key not in delta:
                continue
            row = delta[key]
            require(row["previous"] == prior[key]["status"], "changed predecessor")
            new = row["status"]
            if new in ("matched", "header", "explicit", "default"):
                require((f == "process" and new in ("matched", "header")) or
                        (f == "signal_event" and new in ("explicit", "default")), "wrong temporal family")
                counts[f][row["previous"]] -= 1
                counts[f]["assertion_span" if new == "matched" else "macro_"+new] += 1
    result = {}
    for f, total in sizes.items():
        require(f in counts and sum(counts[f].values()) == total, "incomplete status partition")
        result[f] = dict(total=total, statuses={s: dict(count=n, percent=percent(n, total))
                                              for s, n in sorted(counts[f].items()) if n})
    return dict(schema="native_family_baseline_v1", **ids, total=census["total"], families=result,
                inputs={k: digest(v) for k, v in reports.items()})
