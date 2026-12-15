import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.rq_links import addresses
from rtlprep.rq_typed_recovery import recover_one
from rtlprep.typed_layout import Types


def test_index_uses_declaration_not_folded_tag():
    param = dict(kind="Parameter", name="P", addr=1, isLocal=True, value="2", type="int")
    ref = dict(kind="NamedValue", symbol="1 P", type="int", constant="2")
    selector = dict(kind="BinaryOp", op="Multiply", left=ref,
                    right=dict(kind="IntegerLiteral", type="int", value="3"), type="int", constant="6")
    expr = dict(kind="ElementSelect", value=dict(type="logic[0:7][3:0]"), selector=selector, type="logic[3:0]")
    ast = dict(design=dict(members=[]), top=dict(body=dict(members=[param, expr])))
    row = dict(ast_path="/top/body/members/1", instance_ast_path="/top")
    def check():
        return recover_one(ast, row, Types(ast), addresses(ast))
    assert check()["offset"] == 4
    selector["constant"] = "7"
    with pytest.raises(Unsupported):
        check()
    selector["constant"] = "6"
    ref["type"] = "integer"
    with pytest.raises(Unsupported):
        check()
    ref["type"] = "int"
    ast["other"] = param.copy()
    with pytest.raises(Unsupported):
        check()


def test_package_alias_requires_exact_identity():
    enum = dict(kind="EnumType", name="E", addr=1, baseType="logic[2:0]")
    package = dict(kind="Package", name="p", members=[enum])
    expr = dict(kind="Conversion", type="logic[4:0]", operand=dict(type="1 p::E"))
    ast = dict(design=dict(members=[dict(kind="CompilationUnit", members=[package])]), expr=expr)
    def check():
        return recover_one(ast, dict(ast_path="/expr"), Types(ast), addresses(ast))
    assert check()["lsb_first"] == [0, 1, 2, None, None]
    expr["operand"]["type"] = "1 other::E"
    with pytest.raises(Unsupported):
        check()
    expr["operand"]["type"] = "1 p::E"
    ast["duplicate"] = enum.copy()
    with pytest.raises(Unsupported):
        check()
