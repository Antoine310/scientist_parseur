"""Classify refused native assignments without changing delivery status."""
from collections import Counter

from .native_census import census
from .native_ledger import require


def classify(role: str, direction: str | None, empty_adapter: bool) -> str:
    if role != "actual":
        return "body_residual" if role == "body" else "other_role"
    return "output_adapter" if direction == "Out" and empty_adapter else "other_actual"


def build(design, root, reference, ports, delivery):
    ids = {k: reference[k] for k in ("configuration_id", "population_sha256")}
    require(all(report[k] == v for report in (ports, delivery) for k, v in ids.items()), "population")
    records = {(p["instance"], p["slot"]): p for p in ports["items"]}
    require(len(records) == len(ports["items"]), "duplicate connection")
    pending = {(r["instance"], r["slot"]): r["reason"] for r in delivery["items"]
               if r["family"] == "assignment" and r["status"] == "refused"}
    require(len(pending) == sum(r["status"] == "refused" and r["family"] == "assignment"
                                for r in delivery["items"]), "duplicate refusal")
    rows, totals = [], Counter()
    current = None
    connections = {}

    def visit(path, slot, family, node):
        nonlocal current
        key = path, slot
        if family == "instance":
            current = None
            connections.clear()
            slots = [i for i, site in enumerate(reference["instances"][path]["sites"])
                     if site[0] == "connection"]
            connections.update(zip(slots, node.portConnections, strict=True))
        if family == "connection":
            con = connections[slot]
            require(con.expression == node and con.port.name == records[key]["port"]
                    and con.port.direction.name == records[key]["direction"], "changed connection")
            current = (slot, node)
        if family != "assignment" or key not in pending:
            return
        role = reference["instances"][path]["sites"][slot][1]
        reason = pending.pop(key)
        row = dict(instance=path, slot=slot, role=role, reason=reason,
                   left=node.left.kind.name, right=node.right.kind.name)
        direction = None
        if current is not None and current[1] == node:
            port = records[path, current[0]]
            direction = port["direction"]
            row.update(connection=current[0], port=port["port"], direction=direction)
        empty = (reason == "no_syntax" and node.syntax is None and not node.isCompound
                 and not node.isNonBlocking and node.timingControl is None and row["right"] == "EmptyArgument")
        status = classify(role, direction, empty)
        rows.append(dict(row, status=status))
        totals[status] += 1

    require(census(design, root, observe=visit) == reference and not pending, "changed refusals")
    return dict(schema="native_refused_assignments_v1", **ids, items=rows, totals=dict(totals))
