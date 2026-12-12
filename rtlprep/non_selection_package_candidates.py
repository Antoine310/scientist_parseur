"""Local values for direct references to exact package localparams."""

from collections import Counter

from .arithmetic_range_candidates import package_bounds
from .array_dependencies import Unsupported
from .capture_omissions import at
from .consolidated_alu_candidates import digest
from .dynamic_conversion_candidates import endpoint, require
from .enum_member_writes import SYMBOL
from .non_selection_copy_candidates import audit_non_selection_copies
from .non_selection_literal_candidates import BIT_VECTOR, LOGIC_VALUE, MAX_VALUE_COORDINATES, decode
from .parameter_mux_candidates import inventory
from .symbols import SignalResolver
from .typed_layout import raw_layouts


COPY_REFUSAL = "unproven_exact_signal_identity_or_type"


def expand(node, context, resolve, raw, parameters, local_addresses):
    lhs, rhs = node["left"], node["right"]
    typ = lhs.get("type")
    layout = LOGIC_VALUE.fullmatch(typ) if isinstance(typ, str) else None
    require(node.get("kind") == "Assignment" and node.get("op") is None
            and node.get("timingControl") is None and type(node.get("isNonBlocking")) is bool
            and lhs.get("kind") == rhs.get("kind") == "NamedValue"
            and layout is not None and typ == rhs.get("type") == node.get("type"),
            "unsupported_package_assignment")
    nonblocking = node["isNonBlocking"]
    require(context in ("continuous", "AlwaysComb", "AlwaysFF", "AlwaysLatch")
            and (context != "continuous" or not nonblocking), "unsupported_package_context")
    target = endpoint(lhs, resolve, raw)
    require(resolve(rhs) is None, "package_reference_is_signal")
    value = package_value(rhs, parameters, local_addresses)
    require(len(value["values_lsb_first"]) == len(target["bits_lsb_first"]), "package_result_width_disagreement")
    return {"target": target, **value, "nonblocking": nonblocking,
            "observation": "rhs_value_at_assignment_evaluation", "guard_feasibility": "not_proven",
            "permanent_constant": "not_inferred"}


def package_value(expr, parameters, local_addresses):
    """Resolve and independently evaluate a direct binary package localparam."""
    typ = expr.get("type")
    layout = LOGIC_VALUE.fullmatch(typ) if isinstance(typ, str) else None
    require(expr.get("kind") == "NamedValue" and layout is not None, "unsupported_package_value_type")
    symbol = expr.get("symbol")
    match = SYMBOL.fullmatch(symbol) if isinstance(symbol, str) else None
    require(match is not None, "malformed_package_symbol")
    addr, name = match.groups()
    require(addr not in local_addresses, "reference_is_instance_parameter")
    package, decl = parameters.get(addr, (None, {}))
    require(package is not None and decl.get("name") == name and decl.get("type") == typ
            and decl.get("kind") == "Parameter" and decl.get("isLocal") is True
            and decl.get("isPort") is False and decl.get("isBody") is True,
            "unproven_package_localparam_declaration")
    init = decl.get("initializer")
    require(isinstance(init, dict) and init.get("kind") == "Conversion" and init.get("type") == typ,
            "unsupported_package_initializer")
    leaf = init.get("operand")
    require(isinstance(leaf, dict) and leaf.get("kind") == "IntegerLiteral",
            "unsupported_package_initializer")
    leaf_type = leaf.get("type")
    original = BIT_VECTOR.fullmatch(leaf_type) if isinstance(leaf_type, str) else None
    require(original is not None and int(original[1]) == int(layout[1] or 0),
            "unsupported_package_initializer")
    width = int(layout[1]) + 1 if layout[1] is not None else 1
    bits = decode(leaf.get("value"), width, "bit")
    require(decode(decl.get("value"), width, "logic") == bits, "package_declaration_value_disagreement")
    for expr, domain in ((leaf, "bit"), (init, "logic"), (expr, "logic")):
        if "constant" in expr:
            require(decode(expr["constant"], width, domain) == bits, "package_folded_value_disagreement")
    return {
        "package": package,
        "parameter": name,
        "declaration_sha256": digest(decl),
        "values_lsb_first": bits,
    }


def audit_non_selection_package_values(ast, index, graph):
    copies, _ = audit_non_selection_copies(ast, index, graph)
    resolver = SignalResolver(ast, index)
    raw = raw_layouts(index)
    packages = package_bounds(ast)
    _, local = inventory(ast)
    items = []
    reasons, contexts = Counter(), Counter()
    coordinates = 0
    for row in copies["items"]:
        if row.get("reason") != COPY_REFUSAL:
            continue
        receipt = {k: v for k, v in row.items() if k != "reason"}
        items.append(receipt)
        node = at(ast, row["ast_path"])
        owner = row["instance"]
        try:
            result = expand(node, row["context"], lambda e: resolver.resolve_exact(owner, e), raw, packages, local)
        except Unsupported as exc:
            receipt["reason"] = str(exc)
            reasons[str(exc)] += 1
            continue
        receipt["candidate"] = result
        contexts[row["context"]] += 1
        coordinates += len(result["values_lsb_first"])
        require(coordinates <= MAX_VALUE_COORDINATES, "non-selection package value coordinate budget")
    return {
        "schema_version": 1,
        "scope": "non_selection_exact_package_localparam_values",
        "items": items,
        "counts": {"reference_sites": len(items), "admitted": sum(contexts.values()),
                   "refused": sum(reasons.values()), "value_coordinates": coordinates,
                   "admitted_by_context": dict(contexts), "refusals_by_reason": dict(reasons)},
        "historical_graph_promoted": False,
        "design_coverage": "not_measured",
        "functional_influence": "not_proven",
    }, copies
