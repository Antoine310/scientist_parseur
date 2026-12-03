import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.non_selection_enum_mux_candidates import expand
from rtlprep.typed_layout import Types


def example():
    canonical = "10 codes::state_t"
    alias = {"kind": "TypeAlias", "addr": 11, "name": "state_t", "target": canonical}
    member = {"kind": "EnumValue", "addr": 12, "name": "IDLE", "value": "1'b0"}
    definition = {"kind": "EnumType", "addr": 10, "name": "state_t", "baseType": "logic", "members": [member]}
    signals = {"dst": "11 codes::state_t", "src": canonical, "guard": "logic"}
    lhs = {"kind": "NamedValue", "type": signals["dst"], "symbol": "dst"}
    yes = {"kind": "NamedValue", "type": canonical, "symbol": "12 IDLE"}
    no = {"kind": "NamedValue", "type": canonical, "symbol": "src"}
    guard = {"kind": "NamedValue", "type": "logic", "symbol": "guard"}
    rhs = {"kind": "ConditionalOp", "type": canonical, "left": yes, "right": no, "conditions": [{"expr": guard}]}
    node = {"kind": "Assignment", "type": signals["dst"], "left": lhs, "right": rhs, "isNonBlocking": False}
    ast = {"design": {"members": [{"kind": "Package", "name": "codes", "members": [definition, alias]}, node]}}
    return ast, node, lhs, yes, no, guard, signals


def analyze(parts):
    ast, *_, raw = parts
    return expand(ast, {"ast_path": "/design/members/1", "context": "AlwaysComb"},
                  lambda e: e["symbol"] if e["symbol"] in raw else None, raw, Types(ast))


def test_enum_mux_reconciles_exact_aliases_and_keeps_source_kind():
    row, = analyze(example())["coordinates"]
    assert row == {"target_bit": 0, "select_bit": 0, "when_true": {"literal_bit": 0}, "when_false": {"source_bit": 0}}


@pytest.mark.parametrize("index, change, reason", [
    (1, {"isNonBlocking": True}, "unsupported_enum_mux_context"),
    (3, {"symbol": "30 IDLE"}, "unproven_enum_member"),
    (4, {"symbol": "dst"}, "unproven_or_aliased_enum_mux_operand"),
    (4, {"type": "33 foreign::state_t"}, "enum_result_identity_disagreement"),
    (5, {"type": "logic[0:0]"}, "enum_mux_condition_not_scalar"),
])
def test_refusals(index, change, reason):
    nodes = example()
    nodes[index].update(change)
    with pytest.raises(Unsupported, match=reason):
        analyze(nodes)
