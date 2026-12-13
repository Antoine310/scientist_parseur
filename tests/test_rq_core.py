import pytest

from rtlprep.rq_core import direct_binding, omitted_literal


def test_binding_checks_actual_identity_and_formal_coordinates():
    decl = dict(kind="Variable", name="x", type="logic[2:0]", addr=10)
    port = dict(kind="Port", direction="In", name="d", type=decl["type"], addr=11)
    expr = dict(kind="NamedValue", symbol="10 x", type=decl["type"])
    inst = dict(kind="Instance", name="child", body=dict(members=[port]),
                connections=[dict(port=port.copy(), expr=expr)])
    ast = dict(top=dict(kind="Instance", name="top", body=dict(members=[decl, inst])))
    path = "/top/body/members/1"
    row = dict(instance_ast_path=path, ast_path=path + "/connections/0")

    def read():
        return direct_binding(ast, row, {path + "/body/members/0": {"id": "p"}})

    binding = read()
    assert binding["declaration_id"] == "p"
    assert [(b["signal"], b["bit"]) for b in binding["actual_lsb_first"]] == [
        ("top.x", 0), ("top.x", 1), ("top.x", 2)]
    expr["symbol"] = "12 x"
    assert read() is None
    expr["symbol"] = "10 x"
    port["direction"] = "Out"
    assert read() is None
    port["direction"] = "In"
    ast["top"]["body"]["members"].append(decl.copy())
    assert read() is None


@pytest.mark.parametrize("literal", ["1'b10", "1'bx", "5'd3", "5'b0z"])
def test_decline_unknown_or_unsupported_literal(literal):
    node = dict(kind="Assignment", isNonBlocking=False, left=dict(kind="NamedValue", symbol="42 x"),
                right=dict(kind="Conversion", constant=literal))
    assert omitted_literal(node) is None
    node["right"]["constant"] = "5'b11"
    assert omitted_literal(node) == dict(target="x", index=None, width=5, value=3)
    node["isNonBlocking"] = True
    assert omitted_literal(node) is None
