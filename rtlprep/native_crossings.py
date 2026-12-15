"""Single direct port crossing, preserving every local candidate."""
from collections import Counter, defaultdict

from .native_bindings import direct
from .native_census import census
from .native_ledger import require


def join(ports: list, bound: dict, chains: dict) -> tuple[list, dict]:
    writers, readers = defaultdict(list), defaultdict(list)
    for path, block in chains.items():
        for slot, symbol in block["targets"]:
            writers[path, symbol].append(slot)
        for slot, symbols in block["reads"]:
            for symbol in symbols:
                readers[path, symbol].append(slot)
    rows, totals = [], Counter()
    for port in ports:
        child, parent = port["instance"], port["parent"]
        key = child, port["slot"]
        row = dict(instance=child, slot=key[1], direction=port["direction"], parent=parent)
        if "refusal" in port:
            row.update(status="excluded", reason=port["refusal"])
        else:
            require(key in bound and port["direction"] in ("In", "Out"), "missing direct binding")
            pair = bound[key]
            if pair is None:
                row.update(status="unknown_endpoint")
            else:
                outer, inner = pair
                source, sink = (parent, outer), (child, inner)
                if port["direction"] == "Out":
                    source, sink = sink, source
                left, right = writers.get(source, []), readers.get(sink, [])
                status = ("paired" if left and right else "writer_only" if left else
                          "reader_only" if right else "neither")
                row.update(status=status, source=list(source), sink=list(sink), writers=left, readers=right)
                totals["pairs"] += len(left)*len(right)
        totals[row["status"]] += 1
        rows.append(row)
    return rows, dict(totals)


def build(design, root, reference, ports, chains):
    from pyslang import ast
    ids = {k: reference[k] for k in ("configuration_id", "population_sha256")}
    require(all(report[k] == value for report in (ports, chains) for k, value in ids.items()), "population")
    records = {(p["instance"], p["slot"]): p for p in ports["items"]}
    expected = {(path, i) for path, block in reference["instances"].items()
                for i, site in enumerate(block["sites"]) if site[0] == "connection"}
    require(len(records) == len(ports["items"]) and records.keys() == expected, "port partition")
    declarations, pending, bound = {}, {}, {}
    remaining = reference["total"]

    def visit(path, slot, family, node):
        nonlocal remaining
        if family in ("net", "variable"):
            require((path, node) not in declarations, "duplicate declaration")
            declarations[path, node] = slot
        elif family == "instance" and path != design.top:
            sites = reference["instances"][path]["sites"]
            slots = [i for i, site in enumerate(sites) if site[0] == "connection"]
            for i, con in zip(slots, node.portConnections, strict=True):
                key = path, i
                row, formal, expr = records[key], con.port, con.expression
                parent = row["parent"]
                require((formal.name, formal.direction.name) == (row["port"], row["direction"]),
                        "changed port")
                result = direct(formal, expr, parent)
                require(all(row.get(k) == v for k, v in result.items())
                        and ("refusal" in row) == ("refusal" in result), "changed binding")
                if "refusal" in row:
                    continue
                actual = expr.left if row["direction"] == "Out" else expr
                inner = formal.internalSymbol
                if (formal.internalExpr is not None or not isinstance(inner, (ast.NetSymbol, ast.VariableSymbol))
                        or not formal.type.isMatching(inner.type)):
                    bound[key] = None
                else:
                    pending[key] = ((parent, actual.symbol), (path, inner))
        remaining -= 1
        if not remaining:
            for key, (outer, inner) in pending.items():
                bound[key] = ((declarations[outer], declarations[inner])
                              if outer in declarations and inner in declarations else None)
            pending.clear()
            declarations.clear()

    require(census(design, root, observe=visit) == reference and remaining == 0, "changed traversal")
    rows, totals = join(ports["items"], bound, chains["items"])
    return dict(schema="native_port_crossings_v1", **ids, items=rows, totals=totals)
