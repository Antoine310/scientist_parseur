"""Assignment-local unsigned modular arithmetic on defined binary operands."""
from collections import Counter
import re

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import MAX_COORDINATES, endpoint, require
from .enum_conversion_candidates import literal
from .non_selection_literal_candidates import LOGIC_VALUE
from .symbols import SignalResolver
from .typed_layout import raw_layouts


def literal_leaf(expr):
    return (isinstance(expr, dict) and (expr.get("kind") == "IntegerLiteral"
            or (expr.get("kind") == "Conversion" and isinstance(expr.get("operand"), dict)
                and expr["operand"].get("kind") == "IntegerLiteral")))


def in_scope(expr):
    if expr.get("kind") != "BinaryOp" or expr.get("op") not in ("Add", "Subtract"):
        return False
    a, b = expr.get("left"), expr.get("right")
    return (all(isinstance(e, dict) and (e.get("kind") == "NamedValue" or literal_leaf(e))
                for e in (a, b)) and any(e.get("kind") == "NamedValue" for e in (a, b)))


def constant_value(expr, width):
    leaf = expr["operand"] if expr["kind"] == "Conversion" else expr
    token, typ = leaf.get("value"), leaf.get("type")
    require(isinstance(token, str) and len(token) <= 80, "unsupported_arithmetic_literal")
    if typ == "int":
        require(re.fullmatch(r"[0-9]{1,10}", token) is not None, "unsupported_arithmetic_literal")
        value = int(token)
        require(value < (1 << 31), "unsupported_arithmetic_literal")
    else:
        m = re.fullmatch(r"(?:bit|logic)\[([0-9]{1,2}):0\]", typ or "")
        require(m is not None and int(m[1]) < 64, "unsupported_arithmetic_literal_type")
        value = literal(token, int(m[1]) + 1)
    require(leaf.get("constant", token) == token, "arithmetic_literal_fold_disagreement")
    require(0 <= value < (1 << width), "arithmetic_literal_overflow")
    folded = expr.get("constant")
    if expr["kind"] == "Conversion" or folded is not None:
        require(literal(folded, width) == value, "arithmetic_literal_fold_disagreement")
    return {"constant": value, "source_literal": token, "converted_constant": folded or token,
            "bits_lsb_first": [(value >> i) & 1 for i in range(width)]}


def expand(node, context, resolve, raw):
    lhs, rhs = node["left"], node["right"]
    require(context in ("continuous", "AlwaysComb"), "unsupported_arithmetic_context")
    require(node.get("kind") == "Assignment" and node.get("isNonBlocking") is False
            and node.get("op") is None and node.get("timingControl") is None,
            "unsupported_arithmetic_assignment")
    require(lhs.get("kind") == "NamedValue" and in_scope(rhs), "not_direct_arithmetic")
    a, b = rhs["left"], rhs["right"]
    typ = lhs.get("type")
    require(isinstance(typ, str) and LOGIC_VALUE.fullmatch(typ)
            and typ == node.get("type") == rhs.get("type") == a.get("type") == b.get("type"),
            "arithmetic_type_disagreement")
    require("constant" not in rhs, "constant_tag_outside_dynamic_scope")
    target = endpoint(lhs, resolve, raw)
    width = len(target["bits_lsb_first"])
    left, right = (endpoint(e, resolve, raw) if e["kind"] == "NamedValue"
                   else constant_value(e, width) for e in (a, b))
    signals = [v["signal"] for v in (target, left, right) if "signal" in v]
    require(len(signals) == len(set(signals)), "aliased_arithmetic_endpoints_outside_scope")
    subtract = rhs["op"] == "Subtract"
    return {"operator": rhs["op"], "target": target, "left": left, "right": right,
            "width": width, "modulus": 1 << width, "initial_carry": int(subtract),
            "invert_right_bits": subtract,
            "coordinates": [{"target_bit": i, "left_position": i, "right_position": i,
                             "carry_in": i, "carry_out": i + 1} for i in range(width)],
            "full_adder_table": {f"{a}{b}{c}": {"sum": (a+b+c) % 2, "carry": (a+b+c)//2}
                                 for a in range(2) for b in range(2) for c in range(2)},
            "final_carry": "discarded", "model_domain": "defined_binary_inputs_only",
            "observation": "rhs_at_assignment_evaluation_not_final_target",
            "guard_feasibility": "not_proven", "functional_influence": "not_proven",
            "permanent_constant": "not_inferred"}


def audit_arithmetic(ast, index, remaining):
    resolver, raw = SignalResolver(ast, index), raw_layouts(index)
    items, refusals, coordinates = [], Counter(), 0
    for row in remaining:
        if row["non_conversion_kind"] != "BinaryOp" or not in_scope(at(ast, row["non_conversion_ast_path"])):
            continue
        receipt = dict(row)
        items.append(receipt)
        owner = row["instance"]
        try:
            require(isinstance(owner, str), "unproven_instance")
            candidate = expand(at(ast, row["ast_path"]), row["context"],
                               lambda e: resolver.resolve_exact(owner, e), raw)
        except Unsupported as exc:
            receipt["reason"] = str(exc)
            refusals[str(exc)] += 1
            continue
        receipt["candidate"] = candidate
        coordinates += len(candidate["coordinates"])
        require(coordinates <= MAX_COORDINATES, "non-selection arithmetic coordinate budget")
    return {"schema_version": 1, "scope": "non_selection_direct_modular_arithmetic",
            "items": items, "counts": {"sites": len(items), "admitted": len(items) - sum(refusals.values()),
            "refused": sum(refusals.values()), "output_coordinates": coordinates,
            "refusals_by_reason": dict(refusals)}, "historical_graph_promoted": False,
            "new_historical_edges": 0, "design_coverage": "not_measured", "functional_influence": "not_proven"}
