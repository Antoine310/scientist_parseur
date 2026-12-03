import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.omitted_enum_mux_candidates import binary_guard, branch, local_enum, package_enum_path


def integer(n):
    return {"kind": "IntegerLiteral", "type": "int", "value": str(n)}


def select_bit():
    return {"kind": "ElementSelect", "type": "logic", "selector": integer(25),
            "value": {"kind": "NamedValue", "type": "logic[31:0]", "symbol": "11 word"}}


def compare_range():
    return {
        "kind": "BinaryOp", "op": "Equality", "type": "logic",
        "left": {"kind": "RangeSelect", "type": "logic[19:15]", "selectionKind": "Simple",
                 "value": select_bit()["value"], "left": integer(19), "right": integer(15)},
        "right": {"kind": "Conversion", "type": "logic[4:0]", "constant": "5'b0",
                  "operand": {"kind": "IntegerLiteral", "type": "bit[4:0]", "value": "5'b0"}},
    }


def guard(expr):
    def resolve(node):
        return "top.word" if node.get("symbol") == "11 word" else None
    return binary_guard(expr, resolve, {"top.word": "logic[31:0]"},
                        {"top.word": ("logic", ((31, 0),), ())})


def test_bit_guard_exact_coordinate():
    assert guard(select_bit()) == (
        {"kind": "selected_bit", "signal": "top.word", "bits_lsb_first": [25], "compare_value": 1}, "")


def test_range_guard_exact_coordinates():
    assert guard(compare_range()) == (
        {"kind": "selected_range_equality", "signal": "top.word",
         "bits_lsb_first": [15, 16, 17, 18, 19], "compare_value": 0}, "/left")


@pytest.mark.parametrize("change", [
    lambda x: x.update(op="CaseEquality"),
    lambda x: x["left"].update(selectionKind="IndexedUp"),
    lambda x: x["left"]["value"].update(symbol="12 word"),
    lambda x: x["left"].update(type="logic[4:0]"),
    lambda x: x["left"].update(left=integer(33)),
    lambda x: x["right"].update(type="logic[5:0]"),
    lambda x: x["right"].update(isImplicit=False),
    lambda x: x["right"].update(constant="5'b1"),
    lambda x: x["right"]["operand"].update(value="5'bx"),
    lambda x: x.update(constant="1'b1"),
])
def test_guard_refuses_unproven_shapes(change):
    expr = compare_range()
    change(expr)
    with pytest.raises(Unsupported):
        guard(expr)


@pytest.mark.parametrize("symbol", ["12 ITEM", "13 HOMONYM", "ITEM"])
def test_branch_requires_exact_enum_identity(symbol):
    expr = {"kind": "NamedValue", "type": "13 pkg::mode", "symbol": symbol}
    with pytest.raises(Unsupported, match="unproven_enum_member"):
        branch(expr, "13 pkg::mode", lambda _: None, {"13 ITEM": ("ITEM", 1, "explicit")}, 2)


def test_anonymous_enum_lookup_is_local_and_exact():
    typ = {"kind": "EnumType", "addr": 42, "name": "", "members": []}
    member = {"kind": "Instance", "body": {"kind": "InstanceBody", "name": "mod",
                                         "members": [typ, {"kind": "Assignment"}]}}
    ast = {"members": [member]}
    site = "/members/0/body/members/1"
    assert local_enum(ast, site, "42 mod.e$2") == (typ, "/members/0/body/members/0")
    for token in ("43 mod.e$2", "42 other.e$2", "42 mod", "42 other::state"):
        with pytest.raises(Unsupported):
            local_enum(ast, site, token)
    member["body"]["members"].append(dict(typ))
    with pytest.raises(Unsupported, match="unproven_local_enum_declaration"):
        local_enum(ast, site, "42 mod.e$2")


def test_package_type_pointer_works_with_empty_compilation_units():
    typ = {"kind": "EnumType", "addr": 42, "name": "state"}
    ast = {"design": {"members": [{"kind": "CompilationUnit"},
                                 {"kind": "Package", "members": [dict(typ), typ]}]}}
    assert package_enum_path(ast, typ) == "/design/members/1/members/1"
