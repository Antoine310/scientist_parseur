"""Direct integral parent bindings joined to native census ordinals."""
from collections import Counter

from .completeness_reference import digest
from .native_census import active_instances
from .native_hierarchy import elaborate
from .runner import fingerprint


def direct(port, expr, parent):
    from pyslang import ast
    if expr is None:
        return dict(refusal="no_expression")
    if port.direction.name == "Out":
        if (not isinstance(expr, ast.AssignmentExpression) or expr.isCompound
                or expr.isNonBlocking or expr.timingControl is not None
                or expr.right.kind.name != "EmptyArgument"):
            return dict(refusal="output_adapter")
        expr = expr.left
    elif port.direction.name != "In":
        return dict(refusal="direction")
    if not isinstance(expr, ast.NamedValueExpression) or expr.hasHierarchicalReference:
        return dict(refusal="expression_" + expr.kind.name)
    symbol = expr.symbol
    if not isinstance(symbol, (ast.NetSymbol, ast.VariableSymbol)):
        return dict(refusal="symbol_" + symbol.kind.name)
    owner = symbol.parentScope.containingInstance
    if owner is None or owner.hierarchicalPath != parent or not symbol.hierarchicalPath.startswith(parent + "."):
        return dict(refusal="foreign_scope")
    if not port.type.isIntegral or not symbol.type.isIntegral:
        return dict(refusal="non_integral")
    if (not symbol.type.isMatching(port.type) or not expr.type.isMatching(port.type)
            or symbol.type.bitWidth != port.type.bitWidth):
        return dict(refusal="type_mismatch")
    return dict(signal=symbol.hierarchicalPath, width=port.type.bitWidth,
                signed=port.type.isSigned, four_state=port.type.isFourState)


def bindings(design, hierarchy, census, *, observe=None):
    frontend, compilation, original = elaborate(design)
    from pyslang import ast
    if (original != census["source_fingerprint"] or original != hierarchy["source_fingerprint"]
            or census["population_sha256"] != digest(census["instances"])):
        raise ValueError("unmatched native reference")
    instances, _ = active_instances(compilation.getRoot().topInstances[0])
    records = {r["path"]: r for r in hierarchy["instances"]}
    if (len(records) != len(hierarchy["instances"]) or records.keys() != instances.keys()
            or records.keys() != census["instances"].keys()):
        raise ValueError("instance population mismatch")
    rows = []
    for path in sorted(records):
        inst, record = instances[path], records[path]
        sites = census["instances"][path]["sites"]
        slots = [i for i, site in enumerate(sites) if site[0] == "connection"]
        if path == design.top:
            if slots:
                raise ValueError("unexpected top connection")
            continue
        for slot, port, formal, ordered in zip(slots, inst.body.portList, record["ports"],
                                               inst.portConnections, strict=True):
            con = inst.getPortConnection(port)
            if (not isinstance(port, ast.PortSymbol) or con is None or ordered.port != port
                    or con.port != port or (port.name, port.direction.name) != (formal["name"], formal["direction"])
                    or (port.type.bitWidth if port.type.isIntegral else None) != formal["packed_width"]):
                raise ValueError("unmatched child port")
            if observe is not None:
                observe(path, slot, port, con.expression, record["parent"])
            rows.append(dict(instance=path, slot=slot, parent=record["parent"], port=port.name,
                             direction=port.direction.name, source=sites[slot][2],
                             **direct(port, con.expression, record["parent"])))
    if fingerprint(design) != original:
        raise ValueError("changed native design")
    return dict(schema="native_direct_ports_v1", configuration_id=census["configuration_id"],
                population_sha256=census["population_sha256"], items=rows,
                totals=dict(Counter(r.get("refusal", "bound") for r in rows)))
