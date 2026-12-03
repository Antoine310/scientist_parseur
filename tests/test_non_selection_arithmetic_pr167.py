import pytest
from rtlprep.array_dependencies import Unsupported
from rtlprep.non_selection_arithmetic_candidates import expand, in_scope


def example(op="Add", constant=None):
    typ = "logic[3:0]"
    def named(s):
        return {"kind": "NamedValue", "type": typ, "symbol": s}
    a, b = named("2 a"), named("3 b")
    if constant is not None:
        b = {"kind": "Conversion", "type": typ, "constant": "4'b1",
             "operand": {"kind": "IntegerLiteral", "type": "bit[0:0]", "value": "1'b1", "constant": "1'b1"}}
    return {"kind": "Assignment", "type": typ, "isNonBlocking": False,
            "left": named("1 dst"), "right": {"kind": "BinaryOp", "type": typ, "op": op, "left": a, "right": b}}


def analyze(node, context="AlwaysComb"):
    return expand(node, context, lambda e: {"1 dst": "top.dst", "2 a": "top.a", "3 b": "top.b"}.get(e.get("symbol")),
                  {f"top.{k}": "logic[3:0]" for k in ("dst", "a", "b")})


@pytest.mark.parametrize("op", ["Add", "Subtract"])
@pytest.mark.parametrize("constant", [None, 1])
def test_arithmetic(op, constant):
    c = analyze(example(op, constant))
    assert c["modulus"] == 16 and len(c["coordinates"]) == 4
    for a in range(16):
        for b in ([1] if constant else range(16)):
            carry = c["initial_carry"]
            result = 0
            for i in range(4):
                x = (a >> i) & 1
                y = ((b >> i) & 1) ^ c["invert_right_bits"]
                t = c["full_adder_table"][f"{x}{y}{carry}"]
                result |= t["sum"] << i
                carry = t["carry"]
            assert result == (a+b if op == "Add" else a-b) % 16


@pytest.mark.parametrize("change,reason", [
    (lambda n: n.update(isNonBlocking=True), "unsupported_arithmetic_assignment"),
    (lambda n: n["right"].update(op="Multiply"), "not_direct_arithmetic"),
    (lambda n: n["right"]["left"].update(type="logic signed[3:0]"), "arithmetic_type_disagreement"),
    (lambda n: n["right"]["left"].update(symbol="1 dst"), "aliased_arithmetic_endpoints_outside_scope"),
    (lambda n: n["right"]["left"].update(symbol="7 missing"), "unproven_exact_signal_identity_or_type"),
    (lambda n: n["right"]["left"].update(constant="4'b1"), "constant_tag_outside_dynamic_scope"),
    (lambda n: n["right"]["right"].update(constant="4'b0"), "arithmetic_literal_fold_disagreement"),
])
def test_refusals(change, reason):
    n = example(constant=1)
    change(n)
    with pytest.raises(Unsupported, match=reason):
        analyze(n)


def test_sequential():
    with pytest.raises(Unsupported, match="unsupported_arithmetic_context"):
        analyze(example(), "AlwaysFF")


def test_scope():
    n = example()
    assert in_scope(n["right"])
    n["right"]["left"] = {"kind": "Conversion", "operand": {"kind": "NamedValue"}}
    assert not in_scope(n["right"])
