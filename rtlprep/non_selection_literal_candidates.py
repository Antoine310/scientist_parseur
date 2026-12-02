"""Statement-local values of equal-width unsigned bit-to-logic literals."""

import re
from collections import Counter

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import endpoint, require
from .enum_conversion_candidates import literal as radix_literal
from .non_selection_inventory import audit_non_selection_inventory
from .state_conversion_candidates import literal_bits, state_map
from .symbols import SignalResolver
from .typed_layout import raw_layouts


BIT_VECTOR = re.compile(r"bit\[([0-9]{1,5}):0\]")
LOGIC_VALUE = re.compile(r"logic(?:\[([0-9]{1,5}):0\])?")
MAX_VALUE_COORDINATES = 32768


def decode(raw, width, domain):
    # Slang can print wide decimal source tokens as sized hexadecimal.
    if isinstance(raw, str) and re.match(r"[1-9][0-9]?'[oOhH]", raw):
        return list(reversed(format(radix_literal(raw, width), f"0{width}b")))
    return literal_bits(raw, width, domain)


def expand(node, context, resolve, raw):
    lhs, rhs = node["left"], node["right"]
    require(lhs.get("kind") == "NamedValue", "not_named_literal_target")
    require(rhs.get("kind") == "Conversion" and isinstance(rhs.get("operand"), dict)
            and rhs["operand"].get("kind") == "IntegerLiteral", "not_direct_literal_conversion")
    leaf = rhs["operand"]
    source_type, result_type = leaf.get("type"), rhs.get("type")
    source = BIT_VECTOR.fullmatch(source_type) if isinstance(source_type, str) else None
    dest = LOGIC_VALUE.fullmatch(result_type) if isinstance(result_type, str) else None
    require(source is not None and dest is not None, "not_unsigned_bit_to_logic")
    require(int(source[1]) == int(dest[1] or 0), "literal_conversion_width_disagreement")
    require(node.get("kind") == "Assignment" and node.get("type") == lhs.get("type") == rhs.get("type")
            and node.get("op") is None and node.get("timingControl") is None
            and type(node.get("isNonBlocking")) is bool, "unsupported_literal_assignment")
    nonblocking = node["isNonBlocking"]
    require(context in ("continuous", "AlwaysComb", "AlwaysFF", "AlwaysLatch")
            and (context != "continuous" or not nonblocking), "unsupported_literal_context")
    target = endpoint(lhs, resolve, raw)
    width = len(target["bits_lsb_first"])
    table = state_map("bit", "logic")
    contents = decode(leaf.get("value"), width, "bit")
    values = [table[bit] for bit in contents]
    for expr, domain, expected in ((leaf, "bit", contents), (rhs, "logic", values)):
        if "constant" in expr:
            require(decode(expr["constant"], width, domain) == expected, "state_literal_tag_disagreement")
    return {
        "target": target,
        "source_type": source_type,
        "result_type": result_type,
        "values_lsb_first": values,
        "nonblocking": nonblocking,
        "state_map": table,
        "observation": "rhs_value_at_assignment_evaluation",
        "guard_feasibility": "not_proven",
        "permanent_constant": "not_inferred",
    }


def audit_non_selection_literals(ast, index, graph):
    inventory, _ = audit_non_selection_inventory(ast, index, graph)
    resolver = SignalResolver(ast, index)
    raw = raw_layouts(index)
    items = []
    reasons, contexts = Counter(), Counter()
    coordinates = 0
    for row in inventory["items"]:
        if row["non_conversion_kind"] != "IntegerLiteral":
            continue
        receipt = dict(row)
        items.append(receipt)
        owner = row["instance"]
        node = at(ast, row["ast_path"])
        try:
            candidate = expand(node, row["context"], lambda e: resolver.resolve_exact(owner, e), raw)
        except Unsupported as exc:
            receipt["reason"] = str(exc)
            reasons[str(exc)] += 1
            continue
        receipt["candidate"] = candidate
        contexts[row["context"]] += 1
        coordinates += len(candidate["values_lsb_first"])
        require(coordinates <= MAX_VALUE_COORDINATES, "non-selection literal coordinate budget")
    return {
        "schema_version": 1,
        "scope": "non_selection_equal_width_unsigned_bit_to_logic_literals",
        "items": items,
        "counts": {"integer_sites": len(items), "admitted": sum(contexts.values()),
                   "refused": sum(reasons.values()), "value_coordinates": coordinates,
                   "admitted_by_context": dict(contexts), "refusals_by_reason": dict(reasons)},
        "historical_graph_promoted": False,
        "design_coverage": "not_measured",
        "functional_influence": "not_proven",
    }, inventory
