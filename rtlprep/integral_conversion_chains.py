"""Compose bounded, binary integral conversions at an exact RHS occurrence."""

from collections import Counter
import re

from .array_dependencies import Unsupported
from .bit_widths import integral_shape, width
from .capture_omissions import at
from .dynamic_conversion_candidates import endpoint, position_map, require
from .symbols import SignalResolver
from .typed_layout import raw_layouts

MAX_STAGES = 8
TYPE = re.compile(r"(?:logic|bit)(?: signed| unsigned)?(?:\[\d{1,5}:\d{1,5}\])?|int(?: signed| unsigned)?")
LITERAL = re.compile(r"(-?)([1-9][0-9]?)'([sS]?)([bBoOdDhH])([0-9a-fA-F]+)")


def shape(node):
    """Recognize only scalar, one packed dimension, and the SV int atom."""
    spelling = node.get("type")
    require(isinstance(spelling, str) and TYPE.fullmatch(spelling), "unsupported_chain_integral_type")
    layout = integral_shape(spelling)
    require(layout is not None and width(layout) <= 64, "unsupported_chain_integral_layout")
    # SystemVerilog int is four-state. The legacy position helper's
    # atom classification is outside this contract.
    return (*layout[:3], not spelling.startswith("bit"))


def conversions(node, path):
    stages = []
    while node.get("kind") == "Conversion":
        require(len(stages) < MAX_STAGES, "conversion_chain_depth")
        stages.append((path, node))
        node = node.get("operand")
        require(isinstance(node, dict), "missing_conversion_operand")
        path += "/operand"
    return node, path, list(reversed(stages))


def apply(values, source, dest, fill):
    require(len(values) == width(source), "conversion_input_width")
    if source[3] != dest[3]:
        require(width(source) == width(dest) and source[2] == dest[2],
                "conversion_state_width_or_signedness_changed")
        return "binary_state_conversion", list(values)
    mode, positions = position_map(source, dest)
    return mode, [fill if p is None else values[p] for p in positions]


def literal_bits(raw, layout):
    n = width(layout)
    require(isinstance(raw, str) and len(raw) <= 70, "unsupported_chain_literal")
    if re.fullmatch(r"-?[0-9]+", raw):
        value = int(raw)
        lo, hi = (-(1 << (n - 1)), 1 << (n - 1)) if layout[2] else (0, 1 << n)
        require(lo <= value < hi, "chain_literal_overflow")
    else:
        match = LITERAL.fullmatch(raw)
        require(match is not None, "unsupported_chain_literal")
        neg, size, signed, radix, digits = match.groups()
        require(int(size) == n and bool(signed) == layout[2]
                and (not neg or bool(signed)), "chain_literal_type_disagreement")
        try:
            value = int(digits, {"b": 2, "o": 8, "d": 10, "h": 16}[radix.lower()])
        except ValueError as exc:
            raise Unsupported("malformed_chain_literal_digits") from exc
        limit = 1 << (n - bool(neg))
        require(value < limit or (neg and value == limit), "chain_literal_overflow")
        value = -value if neg else value
    return [str((value >> bit) & 1) for bit in range(n)]


def value_chain(rhs, path):
    leaf, leaf_path, stages = conversions(rhs, path)
    require(leaf.get("kind") == "IntegerLiteral" and len(stages) >= 2, "not_literal_conversion_chain")
    current = shape(leaf)
    values = literal_bits(leaf.get("value"), current)
    if "constant" in leaf:
        require(literal_bits(leaf["constant"], current) == values, "chain_constant_disagreement")
    steps = []
    source_type = leaf["type"]
    for stage_path, node in stages:
        dest = shape(node)
        mode, values = apply(values, current, dest, "0")
        if "constant" in node:
            require(literal_bits(node["constant"], dest) == values, "chain_constant_disagreement")
        steps.append({"ast_path": stage_path, "input_type": source_type, "output_type": node["type"],
                      "mode": mode, "values_lsb_first": values})
        current, source_type = dest, node["type"]
    return {"leaf_ast_path": leaf_path, "stages": steps, "values_lsb_first": values}


def audit_literal_chains(ast, index, remaining):
    resolver = SignalResolver(ast, index)
    raw = raw_layouts(index)
    items = []
    counts = Counter(admitted=0, refused=0, value_coordinates=0)
    for row in remaining:
        if row["non_conversion_kind"] != "IntegerLiteral" or len(row["conversions"]) < 2:
            continue
        path, owner = row["ast_path"], row["instance"]
        assignment = at(ast, path)
        lhs, rhs = assignment["left"], assignment["right"]
        record = {**row}
        items.append(record)
        try:
            require(row["context"] in ("continuous", "AlwaysComb", "AlwaysFF", "AlwaysLatch")
                    and assignment.get("kind") == "Assignment"
                    and assignment.get("op") is None and assignment.get("timingControl") is None
                    and type(assignment.get("isNonBlocking")) is bool
                    and (row["context"] != "continuous" or assignment["isNonBlocking"] is False)
                    and assignment.get("type") == lhs.get("type") == rhs.get("type"),
                    "unsupported_chain_assignment")
            target = endpoint(lhs, lambda expr: resolver.resolve_exact(owner, expr), raw)
            model = value_chain(rhs, path + "/right")
            require(len(target["bits_lsb_first"]) == len(model["values_lsb_first"]), "chain_target_width")
            record["candidate"] = {**model, "target": target, "nonblocking": assignment["isNonBlocking"],
                                   "observation": "rhs_value_at_assignment_evaluation"}
            counts["admitted"] += 1
            counts["value_coordinates"] += len(target["bits_lsb_first"])
        except Unsupported as exc:
            record["reason"] = str(exc)
            counts["refused"] += 1
    return {"schema_version": 1, "scope": "local_binary_literal_conversion_chains",
            "model_domain": "defined_binary_inputs_only", "items": items, "counts": dict(counts, sites=len(items)),
            "historical_graph_promoted": False, "functional_influence": "not_proven"}
