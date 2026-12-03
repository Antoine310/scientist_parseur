import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.non_selection_packed_transfer_candidates import expand


def example():
    typ = "logic[0:1][5:3]"
    lhs = {"kind": "NamedValue", "symbol": "dst", "type": typ}
    rhs = {"kind": "NamedValue", "symbol": "src", "type": typ}
    node = {"kind": "Assignment", "type": typ, "left": lhs, "right": rhs, "isNonBlocking": False}
    return node, lhs, rhs


def analyze(node):
    raw = {name: "logic[0:1][5:3]" for name in ("dst", "src")}
    return expand(node, "continuous", lambda expr: expr["symbol"] if expr["symbol"] in raw else None, raw)


def test_two_axes_keep_their_declared_directions_and_order():
    result = analyze(example()[0])
    assert [c["target_indices"] for c in result["coordinates"]] == [
        [1, 3], [1, 4], [1, 5], [0, 3], [0, 4], [0, 5]]
    assert result["coordinates"][-1] == {"target_indices": [0, 5], "source_indices": [0, 5]}


@pytest.mark.parametrize("index, change, reason", [
    (0, {"isNonBlocking": True}, "unsupported_packed_transfer_context"),
    (1, {"kind": "MemberAccess"}, "not_named_packed_transfer_target"),
    (2, {"type": "logic[1:0][5:3]"}, "packed_transfer_type_disagreement"),
    (2, {"symbol": "dst"}, "unproven_or_aliased_packed_source"),
    (2, {"kind": "UnbasedUnsizedIntegerLiteral", "value": "6'bx"}, "not_uniform_binary_packed_fill"),
])
def test_refusals(index, change, reason):
    nodes = example()
    nodes[index].update(change)
    with pytest.raises(Unsupported, match=reason):
        analyze(nodes[0])
