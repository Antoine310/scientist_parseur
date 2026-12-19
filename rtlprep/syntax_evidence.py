"""Existing elaboration facts for sites without a node of their own in the syntax forest."""
from collections import defaultdict

from .native_baseline import indexed
from .native_ledger import require, keyed
from .syntax_map import DETACHED, SCHEMA

# The value is not a priority list. All applicable receipts are retained together.
ALTERNATIVES = {
    "assignment": ("adapters", "written"),
    "connection": ("ports", "slices", "residual"),
    "conversion": ("positions",),
    "element_select": ("positions", "domains"),
    "range_select": ("positions", "domains"),
    "member_access": ("delivery",),
    "genvar": ("identifiers",),
    "parameter": ("iterations",),
}


def supplement(data: dict, views: dict) -> dict:
    """Retain negative evidence. Never synthesize a source expression from a bit mapping."""
    require(data["schema"] == SCHEMA and data["census"] == views["census"], "foreign syntax census")
    other = defaultdict(dict)
    for name in sorted({v for group in ALTERNATIVES.values() for v in group}):
        report = views["constructs" if name == "iterations" else name]
        require(all(report[k] == data[k] for k in ("configuration_id", "population_sha256")),
                "foreign alternate receipt")
        if name == "iterations":
            table = {}
            for owner, group in report["links"].items():
                for row in group:
                    key = owner, row["parameter"]
                    require(key not in table, "duplicate implicit parameter")
                    table[key] = row
        else:
            table = indexed(report) if isinstance(report["items"], dict) else keyed(report["items"])
        for owner, targets in data["links"].items():
            sites = data["census"]["instances"][owner]["sites"]
            require(len(targets) == len(sites), "link count")
            for slot, target in enumerate(targets):
                if target >= 0:
                    continue
                family = sites[slot][0]
                if name not in ALTERNATIVES.get(family, ()):
                    continue
                row = table.get((owner, slot))
                if row is not None:
                    if name == "iterations":
                        require(target == DETACHED and sites[row["loop"]][0] == "generate_loop"
                                and sites[row["iteration"]][0] == "generate_iteration", "iteration origin")
                    other[owner].setdefault(str(slot), {})[name] = row
    return dict(other)
