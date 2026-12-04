import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.writer_process_inventory import scan


def lhs(symbol):
    return {"kind": "NamedValue", "symbol": symbol}


def assignment(storage):
    return {"kind": "Assignment", "left": storage, "isNonBlocking": False}


def resolve(node):
    return node["symbol"]


def test_index_read_is_distinguished_from_a_write_to_the_index_signal():
    addr = {"kind": "ElementSelect", "value": lhs("out"), "selector": lhs("target")}
    expression = {"kind": "List", "list": [assignment(addr), assignment(lhs("target"))]}
    assert scan(expression, "/p", "target", resolve) == (["/p/list/1"], 2)


def test_partial_target_or_opaque_call_prevents_a_closed_inventory():
    part = {"kind": "ElementSelect", "value": lhs("target"), "selector": lhs("idx")}
    with pytest.raises(Unsupported, match="partial_target_write"):
        scan(assignment(part), "/p", "target", resolve)
    with pytest.raises(Unsupported, match="unsupported_ast"):
        scan({"kind": "Call"}, "/p", "target", resolve)
