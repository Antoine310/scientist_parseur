"""Opt-in local NBA decisions with fully typed equal-width bitwise parameter operands."""
from .flow import _build_register_flow
from .instance_parameters import InstanceParameters, bits, integral, start


def _operand(node, path, resolve, params, width):
    cast = node.get("kind") == "Conversion"
    base = node["operand"] if cast else node
    source, result = integral(base.get("type")), integral(node.get("type"))
    if (base.get("kind") != "NamedValue" or not source or not result
            or source["width"] != width or result["width"] != width):
        return None
    parameter = params.resolve(path, base)
    signal = resolve(path, base)
    if (signal is None) == (parameter is None):
        return None
    if signal:
        # Even equal-width 4-state to 2-state conversion can change a signal.
        if cast or "constant" in base:
            return None
        return dict(kind="signal", path=signal, type=node["type"])
    if bits(node.get("constant"), result) != parameter["bits"]:
        return None
    return dict(kind="parameter", parameter=parameter, type=node["type"],
                conversion=cast, reference=start(base))


def _qualify(params, path, assignment, resolve, old):
    if any(k not in {"kind", "type", "left", "right", "isNonBlocking"}
           and not k.startswith("source_") for k in assignment):
        return dict(kind="unknown", reason="assignment_modifier")
    if old != {"kind": "unknown", "reason": "condition_unresolved_symbol"}:
        return old
    expr = assignment["right"]
    shape = integral(expr.get("type"))
    if (expr.get("kind") != "BinaryOp" or expr.get("op") not in ("BinaryXor", "BinaryAnd", "BinaryOr")
            or not shape or assignment.get("type") != expr["type"]
            or assignment["left"].get("type") != expr["type"]):
        return old
    args = [_operand(expr[key], path, resolve, params, shape["width"]) for key in ("left", "right")]
    if (not all(args) or {a["kind"] for a in args} != {"signal", "parameter"}
            or any(a["type"] != expr["type"] for a in args)):
        return old
    loc = start(assignment)
    ref = next(a["reference"] for a in args if a["kind"] == "parameter")
    if not loc or not ref or not all(loc.values()) or not all(ref.values()):
        return old
    return dict(kind="parameter_bitwise", operator=expr["op"], operands=args,
                type=expr["type"], shape=shape, location=loc, historical_rhs=old)


def parameter_flow(ast: dict, *, expected_top: str) -> dict:
    """Return a separate view. Never replace the graph's historical register_flow."""
    params = InstanceParameters(ast)

    def qualify(path, assignment, resolve, old):
        return _qualify(params, path, assignment, resolve, old)

    result = _build_register_flow(ast, expected_top, None, qualify)
    result.pop("schema_version")
    return dict(result, schema="parameter_flow_v1",
                qualification="Local syntax only. Equal-width bitwise RHS under binary inputs.")
