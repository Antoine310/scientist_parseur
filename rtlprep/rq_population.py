"""Complementary field checks on v1 unassessed occurrences only."""
from collections import Counter

from .completeness_delta import snapshot
from .completeness_reference import digest


def partition(report):
    rows = snapshot(report)
    if report["status"] != "passed":
        raise ValueError("incomplete projection")
    items = {k: {"family": r["family"], "status": "unchecked"} for k, r in rows.items()
             if r["representation"] == "unassessed"}
    return dict(configuration=report["configuration_id"], population=report["reference_population_sha256"],
                ast=report["ast_sha256"], denominator=digest(sorted(items)), items=items,
                families=dict(Counter(x["family"] for x in items.values())))


def reconcile(report, result):
    original = partition(report)
    if any(result[k] != v for k, v in original.items() if k != "items"):
        raise ValueError("changed reference")
    if {k: v["family"] for k, v in result["items"].items()} != {
            k: v["family"] for k, v in original["items"].items()}:
        raise ValueError("changed membership")


def delta(report, before, after):
    """Report exact changes and family transitions, never rank the statuses."""
    reconcile(report, before)
    reconcile(report, after)
    states = ("unchecked", "match", "partial", "mismatch")
    counts, changes = {}, {}
    for key, old in before["items"].items():
        new = after["items"][key]
        pair = old["status"], new["status"]
        if any(state not in states for state in pair):
            raise ValueError("invalid comparison state")
        group = counts.setdefault(old["family"], Counter())
        group["->".join(pair)] += 1
        if pair[0] != pair[1]:
            changes[key] = list(pair)
    return dict(transitions=counts, changes=changes, before_sha256=digest(before["items"]),
                after_sha256=digest(after["items"]))
