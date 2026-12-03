"""Local binary fills from contextual unbased unsized integer literals."""

from collections import Counter

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import endpoint, require
from .non_selection_literal_candidates import LOGIC_VALUE, MAX_VALUE_COORDINATES, decode
from .symbols import SignalResolver
from .typed_layout import raw_layouts


KIND = "UnbasedUnsizedIntegerLiteral"


def expand(node, context, resolve, raw):
    lhs, rhs = node["left"], node["right"]
    require(lhs.get("kind") == "NamedValue", "not_named_fill_target")
    require(rhs.get("kind") == KIND, "not_direct_fill_literal")
    typ = lhs.get("type")
    require(isinstance(typ, str) and LOGIC_VALUE.fullmatch(typ), "unsupported_fill_type")
    require(node.get("kind") == "Assignment" and node.get("type") == typ == rhs.get("type")
            and node.get("op") is None and node.get("timingControl") is None
            and type(node.get("isNonBlocking")) is bool, "unsupported_fill_assignment")
    nonblocking = node["isNonBlocking"]
    require(context in ("continuous", "AlwaysComb", "AlwaysFF", "AlwaysLatch")
            and (context != "continuous" or not nonblocking), "unsupported_fill_context")
    target = endpoint(lhs, resolve, raw)
    width = len(target["bits_lsb_first"])
    values = decode(rhs.get("value"), width, "logic")
    require(values in (["0"] * width, ["1"] * width), "not_uniform_binary_fill")
    if "constant" in rhs:
        require(decode(rhs["constant"], width, "logic") == values, "fill_constant_tag_disagreement")
    return {
        "target": target,
        "fill": values[0],
        "values_lsb_first": values,
        "nonblocking": nonblocking,
        "observation": "rhs_value_at_assignment_evaluation",
        "guard_feasibility": "not_proven",
        "permanent_constant": "not_inferred",
    }


def audit_fills(ast, index, remaining):
    resolver = SignalResolver(ast, index)
    raw = raw_layouts(index)
    items = []
    refusals = Counter()
    coordinates = 0
    for row in remaining["items"]:
        if row["non_conversion_kind"] != KIND:
            continue
        receipt = dict(row)
        items.append(receipt)
        owner = row["instance"]
        node = at(ast, row["ast_path"])
        try:
            candidate = expand(node, row["context"], lambda e: resolver.resolve_exact(owner, e), raw)
        except Unsupported as exc:
            receipt["reason"] = str(exc)
            refusals[str(exc)] += 1
            continue
        receipt["candidate"] = candidate
        coordinates += len(candidate["values_lsb_first"])
        require(coordinates <= MAX_VALUE_COORDINATES, "non-selection fill coordinate budget")
    return {
        "schema_version": 1,
        "scope": "non_selection_direct_unsigned_binary_fills",
        "items": items,
        "counts": {"sites": len(items), "admitted": len(items) - sum(refusals.values()),
                   "refused": sum(refusals.values()), "value_coordinates": coordinates,
                   "refusals_by_reason": dict(refusals)},
        "historical_graph_promoted": False,
        "design_coverage": "not_measured",
        "functional_influence": "not_proven",
    }
