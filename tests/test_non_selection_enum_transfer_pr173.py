import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.non_selection_enum_transfer_candidates import expand
from rtlprep.typed_layout import Types


def example():
    canonical = "10 codes::state_t"
    alias = {"kind": "TypeAlias", "addr": 11, "name": "state_t", "target": canonical}
    member = {"kind": "EnumValue", "addr": 12, "name": "IDLE", "value": "1'b0"}
    definition = {"kind": "EnumType", "addr": 10, "name": "state_t", "baseType": "logic", "members": [member]}
    signals = {"dst": "11 codes::state_t", "src": canonical}
    lhs = {"kind": "NamedValue", "type": signals["dst"], "symbol": "dst"}
    rhs = {"kind": "NamedValue", "type": signals["src"], "symbol": "src"}
    node = {"kind": "Assignment", "type": signals["dst"], "left": lhs, "right": rhs, "isNonBlocking": True}
    ast = {"design": {"members": [{"kind": "Package", "name": "codes", "members": [definition, alias]}, node]}}
    return ast, node, lhs, rhs, signals


def analyze(parts):
    ast, _, _, _, raw = parts
    return expand(ast, {"ast_path": "/design/members/1", "context": "AlwaysFF"},
                  lambda e: e["symbol"] if e["symbol"] in raw else None, raw, Types(ast))


@pytest.mark.parametrize("literal", [False, True])
def test_direct_scalar_enum_transfers_use_one_coordinate(literal):
    parts = example()
    if literal:
        parts[3]["symbol"] = "12 IDLE"
    result = analyze(parts)
    assert result["base_type"] == "logic" and result["nonblocking"]
    assert result["coordinates"] == [{"target_bit": 0, ("literal_bit" if literal else "source_bit"): 0}]


@pytest.mark.parametrize("part, delta, reason", [
    (1, {"isNonBlocking": False}, "unsupported_enum_transfer_context"),
    (2, {"type": "11 other::state_t"}, "unsupported_enum_transfer_assignment"),
    (3, {"type": "11 other::state_t"}, "enum_result_identity_disagreement"),
    (3, {"symbol": "dst"}, "unproven_or_aliased_enum_transfer_source"),
    (3, {"symbol": "24 IDLE"}, "unproven_enum_member"),
])
def test_refusals(part, delta, reason):
    parts = example()
    parts[part].update(delta)
    with pytest.raises(Unsupported, match=reason):
        analyze(parts)
