"""One outcome per elaborated process. Native inventory and compiler are separate."""
from collections import Counter, defaultdict

from .completeness_reference import digest
from .control_text import headers
from .local_priority import _Block
from .native_census import census
from .native_ledger import keyed, require


def reconcile(reference: dict, rows: list) -> dict:
    indexed = keyed(rows)
    require(indexed.keys() == reference.keys(), "process denominator")
    reasons, counts = Counter(), Counter()
    for key, row in indexed.items():
        kind, _, n, *_ = reference[key]
        require(row["inventory"] == reference[key] and row["writes"] == n, "process identity")
        status = row["status"]
        require(status in ("outside", "compiled", "refused")
                and (status == "outside") == (kind != "AlwaysComb"), "scope drift")
        if status == "refused":
            require(row["reason"] and "rule" not in row, "missing refusal")
            reasons[row["reason"]] += 1
        if status == "compiled":
            require(len(row["rule"]["writes"]) == n > 0 and
                    (row["rule"]["instance"], row["rule"]["process"]) == key, "rule scope")
        counts[status] += 1
    return dict(counts=dict(counts), first_refusals=dict(reasons), results_sha256=digest(rows))


def measure(design, root, ref, delivery, owners, reference, *, compiler=_Block):
    report = headers(design, root, ref, delivery, owners)
    groups = defaultdict(list)
    for w in report["items"]:
        groups[w["instance"], w["process"]].append(w)
    rows = []

    def observe(o, s, family, node, locate):
        if family != "process" or o not in owners:
            return
        key = o, s
        inventory = reference[key]
        group = groups[key]
        row = dict(instance=o, slot=s, inventory=inventory, writes=len(group))
        rows.append(row)
        if node.procedureKind.name != "AlwaysComb":
            row.update(status="outside")
        elif not group or any(w["status"] != "path" for w in group):
            row.update(status="refused", reason="incomplete process")
        else:
            try:
                rule = compiler(o, s, group, report, locate).compile(node, ref["files"])
            except ValueError as exc:
                row.update(status="refused", reason=str(exc))
            else:
                row.update(status="compiled", rule=rule)

    require(census(design, root, observe_location=observe) == ref, "process census drift")
    return dict(configuration_id=ref["configuration_id"], population_sha256=ref["population_sha256"],
                summary=reconcile(reference, rows), items=rows)
