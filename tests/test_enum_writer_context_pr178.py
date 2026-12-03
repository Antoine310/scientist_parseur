import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.enum_writer_context import ancestry


def example():
    write = {"kind": "Assignment"}
    branch = {"kind": "Conditional", "conditions": [{"expr": {"kind": "NamedValue"}}], "ifTrue": write}
    case = {"kind": "Case", "condition": "Normal", "expr": {"kind": "NamedValue"},
            "items": [{"expressions": [{"kind": "IntegerLiteral"}], "stmt": write}], "defaultCase": branch}
    process = {"kind": "ProceduralBlock", "procedureKind": "AlwaysComb", "body": case}
    return {"design": {"members": [process]}}, case


def test_default_and_if_ancestry_are_explicit_and_ordered():
    ast, _ = example()
    result = ancestry(ast, "/design/members/0/body/defaultCase/ifTrue", "AlwaysComb")
    assert result["process_ast_path"] == "/design/members/0"
    assert result["interpretation"] == "syntax_only"
    assert [r["branch"] for r in result["controls"]] == ["defaultCase", "ifTrue"]
    assert "labels_ast_path" not in result["controls"][0]


def test_case_item_preserves_provenance_of_labels():
    ast, _ = example()
    result = ancestry(ast, "/design/members/0/body/items/0/stmt", "AlwaysComb")
    assert result["controls"][0]["labels_ast_path"] == "/design/members/0/body/items/0/expressions"


def test_continuous_writer_has_no_procedural_ancestry():
    ast = {"design": {"members": [{"kind": "ContinuousAssign", "assignment": {"kind": "Assignment"}}]}}
    result = ancestry(ast, "/design/members/0/assignment", "continuous")
    assert result["context"] == "continuous" and result["controls"] == []


@pytest.mark.parametrize("context, mode, reason", [
    ("AlwaysFF", "Normal", "writer_process_identity_disagreement"),
    ("AlwaysComb", "WildX", "unsupported_writer_case_ancestry"),
])
def test_control_mismatches_are_refusals(context, mode, reason):
    ast, case = example()
    case["condition"] = mode
    with pytest.raises(Unsupported, match=reason):
        ancestry(ast, "/design/members/0/body/defaultCase/ifTrue", context)
