import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.typed_layout import Types
from rtlprep.writer_case_guards import binary_case, check_prefix, statement_index
from scripts.oracle_writer_case_guards_pr182 import expected_observations
from scripts.run_writer_case_guards_pr182 import verify_observations


def case_example():
    dtype = "10 codes::state_t"
    definition = {
        "kind": "EnumType", "addr": 10, "name": "state_t", "baseType": "logic[1:0]",
        "members": [
            {"kind": "EnumValue", "addr": 12, "name": "A", "value": "2'b0"},
            {"kind": "EnumValue", "addr": 13, "name": "B", "value": "2'b1"},
        ],
    }
    package = {"kind": "Package", "name": "codes", "members": [definition]}
    node = {
        "kind": "Case", "condition": "Normal",
        "expr": {"kind": "NamedValue", "symbol": "selector", "type": dtype},
        "items": [
            {"expressions": [{"kind": "NamedValue", "symbol": "12 A", "type": dtype}]},
            {"expressions": [{"kind": "NamedValue", "symbol": "13 B", "type": dtype}]},
        ],
    }
    ast = {"design": {"members": [package, node]}}
    return ast, node, {"top.selector": dtype}


def table(ast, node, raw):
    def resolve(expr):
        return "top.selector" if expr["symbol"] == node["expr"]["symbol"] else None
    return binary_case(ast, "/design/members/1", resolve, raw, Types(ast))


def test_disjoint_enum_labels_and_binary_default_complement():
    result = table(*case_example())
    assert result["width"] == 2
    assert result["default_values"] == [2, 3]
    assert [arm[0]["value"] for arm in result["labels_by_item"]] == [0, 1]
    assert result["labels_by_item"][1][0]["ast_path"] == "/design/members/1/items/1/expressions/0"


def test_repeated_case_labels_are_outside_the_contract():
    ast, case, raw = case_example()
    case["items"][1]["expressions"] = case["items"][0]["expressions"]
    with pytest.raises(Unsupported, match="overlapping_writer_case_labels"):
        table(ast, case, raw)


@pytest.mark.parametrize("mode", ["Inside", "WildcardXOrZ", "WildcardJustZ"])
def test_wildcard_matching_is_refused(mode):
    ast, case, raw = case_example()
    case["condition"] = mode
    with pytest.raises(Unsupported, match="unsupported_writer_case_mode"):
        table(ast, case, raw)


@pytest.mark.parametrize("statement", [
    {"kind": "Disable"},
    {"kind": "ExpressionStatement", "expr": {"kind": "Call"}},
    {"kind": "Assignment", "isNonBlocking": True},
    {"kind": "Assignment", "isNonBlocking": False, "timingControl": {"kind": "SignalEvent"}},
    {"kind": "Block", "blockKind": "JoinAny"},
])
def test_interruptible_or_opaque_prefix_is_refused(statement):
    with pytest.raises(Unsupported, match="unsupported_writer_case_prefix"):
        check_prefix([statement])


def test_nested_statement_cannot_pass_as_a_direct_writer():
    with pytest.raises(Unsupported, match="writer_case_requires_direct_statement"):
        statement_index("/body/list/2/ifTrue/expr", "/body/list/", "/expr")
    assert statement_index("/body/list/12/expr", "/body/list/", "/expr") == 12


def test_observation_checks_reject_selector_and_rhs_mutants():
    expected = expected_observations()
    lines = [f"RESULT {i} {i} {expected.get(i, 0)}" for i in range(32)]
    assert verify_observations("\n".join(lines))["next_state_checks"] == 23
    for mutant in ("RESULT 16 15 0", "RESULT 16 16 1"):
        altered = list(lines)
        altered[16] = mutant
        with pytest.raises(AssertionError):
            verify_observations("\n".join(altered))
