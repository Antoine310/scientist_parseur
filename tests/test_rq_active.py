import pytest

from rtlprep.rq_active import closure, from_folder


def design():
    members = [
        dict(kind="EnumType", name="T", addr=1, members=[
            dict(kind="EnumValue", name="V", addr=2, initializer={"symbol": "3 P"})]),
        dict(kind="Parameter", name="P", addr=3, initializer={"symbol": "2 V"}),
    ]
    package = dict(kind="Package", name="pkg", members=members)
    instance = dict(kind="Instance", name="top", body={"symbol": "2 V"})
    return {"design": {"members": [{"kind": "CompilationUnit", "members": [package]}, instance]}}


def test_enum_witness_cycle_and_shorter_path():
    ast = design()
    root, distance, edges = closure(ast, "top")
    enum = "/design/members/0/members/0/members/0"
    param = "/design/members/0/members/0/members/1"
    assert distance == {root: 0, enum: 1, param: 2}
    assert len(edges) == 3 and edges[0]["target"] == enum + "/members/0"
    ast["design"]["members"][1]["extra"] = {"symbol": "3 pkg::P"}
    assert closure(ast, "top")[1][param] == 1


@pytest.mark.parametrize("body", [
    {"symbol": "2 V", "isUninstantiated": True}, {"symbol": "2 other::V"},
    {"type": "2 V"}, {"symbol": "2 V", "addr": 2}, {"symbol": "99 V"},
])
def test_no_speculative_enum_edge(body):
    ast = design()
    ast["design"]["members"][1]["body"] = body
    assert closure(ast, "top")[2] == []


def test_reject_wrong_or_ambiguous_root():
    ast = design()
    with pytest.raises(ValueError, match="configured top"):
        closure(ast, "other")
    ast["design"]["members"].append(dict(name="top", kind="Instance"))
    with pytest.raises(ValueError, match="configured top"):
        closure(ast, "top")


def test_reject_mixed_archives(tmp_path):
    (tmp_path / "completeness.json").write_text('{"ast_sha256":"stale"}')
    (tmp_path / "elaborated_ast.json").write_text('{}')
    with pytest.raises(ValueError, match="digest"):
        from_folder(tmp_path)
