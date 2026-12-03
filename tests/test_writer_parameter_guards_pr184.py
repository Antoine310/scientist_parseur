import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.parameter_mux_candidates import PARAM_TYPE, WORD, inventory
from rtlprep.writer_parameter_guards import exact_parameter_guard
from scripts.run_writer_parameter_guards_pr184 import verify_observations


def example(value=0):
    root_value = {"kind": "IntegerLiteral", "type": "int", "value": str(value)}

    def declaration(address, init):
        return {"kind": "Parameter", "name": "ENABLE", "addr": address, "type": PARAM_TYPE,
                "value": str(value), "isPort": True, "isBody": False, "isLocal": False, "initializer": init}

    def ref(address):
        return {"kind": "NamedValue", "type": PARAM_TYPE, "symbol": f"{address} ENABLE", "constant": str(value)}

    def instance(name, members):
        return {"kind": "Instance", "name": name, "body": {"members": members}}

    root = declaration(10, {"kind": "Conversion", "type": PARAM_TYPE, "operand": root_value})
    inner = declaration(20, ref(10))
    ast = {"design": {"members": [instance("top", [root, instance("child", [inner])])]}}
    return ast, ref(20), inner


def evaluate(ast, expr):
    return exact_parameter_guard(ast, expr, "top.child", lambda owner, term: None, inventory(ast))


@pytest.mark.parametrize("value", [0, 1])
def test_direct_guard_replays_exact_forwarding(value):
    ast, expr, _ = example(value)
    proof = evaluate(ast, expr)
    assert proof["guard_value"] == proof["parameter_value"] == value
    assert [b["declaration_ast_path"] for b in proof["bindings"]] == [
        "/design/members/0/body/members/1/body/members/0", "/design/members/0/body/members/0"]


def test_wrong_owner_and_conflicting_tag_stay_unproven():
    ast, expr, _ = example()
    with pytest.raises(Unsupported, match="unproven_parameter_port_identity"):
        evaluate(ast, {**expr, "symbol": "10 ENABLE"})
    with pytest.raises(Unsupported, match="parameter_value_or_tag_disagreement"):
        evaluate(ast, {**expr, "constant": "1"})


def test_comparison_replays_conversion_before_using_the_folded_tag():
    ast, expr, _ = example()
    constant = {"kind": "IntegerLiteral", "type": "bit[0:0]", "value": "1'b1"}
    guard = {"kind": "BinaryOp", "op": "Equality", "type": "logic", "constant": "1'b0",
             "left": {"kind": "Conversion", "type": WORD, "operand": expr, "constant": "32'd0"},
             "right": {"kind": "Conversion", "type": WORD, "operand": constant, "constant": "32'd1"}}
    assert evaluate(ast, guard)["guard_value"] == 0
    with pytest.raises(Unsupported, match="state_literal_tag_disagreement"):
        evaluate(ast, {**guard, "constant": "1'b1"})


def test_altered_configurations_and_state_checks_are_detected():
    observation = "PARAMETER 0 1 15 13\nPARAMETER 0 1 6 6\nPARAMETER 0 1 7 7\n"
    assert verify_observations(observation, (0, 1))["stimuli"] == 3
    with pytest.raises(AssertionError):
        verify_observations(observation, (1, 0))
    with pytest.raises(AssertionError):
        verify_observations(observation.replace("15 13", "15 15"), (0, 1))
