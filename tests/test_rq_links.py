import pytest

from rtlprep.rq_links import Unsupported, addresses, package_link


def test_package_link_rejects_collision_and_contradiction():
    decl = dict(kind="Parameter", addr=1, name="K", type="logic[1:0]", isLocal=True,
                isPort=False, isBody=True, value="2'b11", initializer=dict(
                    kind="Conversion", type="logic[1:0]", operand=dict(
                        kind="IntegerLiteral", type="bit[1:0]", value="2'b11")))
    node = dict(kind="NamedValue", symbol="1 K", type="logic[1:0]")
    ast = [decl]
    packages = {"1": ("p", decl)}
    assert package_link(ast, node, addresses(ast), packages)["declaration"] == "/0"
    for mutation in [dict(symbol="1 Y"), dict(constant="2'b01"), dict(type="logic")]:
        with pytest.raises(Unsupported):
            package_link(ast, dict(node, **mutation), addresses(ast), packages)
    ast.append(dict(decl))
    with pytest.raises(Unsupported):
        package_link(ast, node, addresses(ast), packages)


def test_packed_row_ascending_and_mutations():
    from rtlprep.rq_packed import packed_row
    decl = dict(kind="Parameter", addr=1, name="P", type="logic[0:1][1:0]", isLocal=True,
                isPort=False, value="4'b0110", initializer={"constant": "4'b0110"})
    idx = dict(kind="Parameter", addr=2, name="K", type="int", isLocal=True, value="0")
    select = dict(kind="ElementSelect", type="logic[1:0]",
                  selector=dict(kind="NamedValue", symbol="2 K", type="int"),
                  value=dict(kind="NamedValue", symbol="1 P", type=decl["type"]))
    ast = {"body": {"members": [decl, idx, select]}}
    path = "/body/members/2/value"
    assert packed_row(ast, path, addresses(ast))["values_lsb_first"] == ["1", "0"]
    idx["value"] = "1"
    assert packed_row(ast, path, addresses(ast))["values_lsb_first"] == ["0", "1"]
    idx["value"] = "2"
    with pytest.raises(Unsupported):
        packed_row(ast, path, addresses(ast))
    idx["value"] = "0"
    decl["initializer"]["constant"] = "4'b0000"
    with pytest.raises(Unsupported):
        packed_row(ast, path, addresses(ast))


def test_cast_requires_bound_text_and_unsigned_input(tmp_path):
    from rtlprep.rq_packed import explicit_cast, file_sha
    path = tmp_path / "test.sv"
    path.write_text("int'(x)")
    cfg = dict(declared_sources=[path.name], opened_files_sha256={path.name: file_sha(path)})
    node = dict(kind="Conversion", type="int", operand=dict(kind="NamedValue", type="bit[1:0]", symbol="1 x"),
                source_file_start=str(path), source_file_end=str(path), source_line_start=1, source_line_end=1,
                source_column_start=1, source_column_end=8)
    assert explicit_cast(node, tmp_path, cfg)["lsb_first"] == [0, 1]+[None]*30
    with pytest.raises(Unsupported):
        explicit_cast(dict(node, operand=dict(node["operand"], type="bit signed[1:0]")), tmp_path, cfg)
    path.write_text("int'(y)")
    with pytest.raises(Unsupported, match="unbound_file"):
        explicit_cast(node, tmp_path, cfg)
    cfg["opened_files_sha256"][path.name] = file_sha(path)
    with pytest.raises(Unsupported, match="explicit_cast"):
        explicit_cast(node, tmp_path, cfg)


def test_direct_roles_do_not_promote_indices_to_writes():
    from rtlprep.rq_premises import direct_role
    ref = {"kind": "NamedValue"}
    ast = {"a": dict(kind="Assignment", left=dict(kind="ElementSelect", selector=ref), right=ref),
           "b": dict(kind="Conditional", conditions=[dict(expr=dict(kind="UnaryOp", operand=ref))]),
           "c": dict(kind="SignalEvent", expr=ref)}
    assert direct_role(ast, "/a/left/selector") == "unknown"
    assert direct_role(ast, "/a/right") == "read"
    assert direct_role(ast, "/b/conditions/0/expr/operand") == "guard"
    assert direct_role(ast, "/c/expr") == "event"
    ast["a"]["left"] = ref
    assert direct_role(ast, "/a/left") == "write"
    ast["a"]["op"] = "Add"
    assert direct_role(ast, "/a/left") == "unknown"
