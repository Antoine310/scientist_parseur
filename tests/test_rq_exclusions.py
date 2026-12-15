from rtlprep.rq_exclusions import role


def test_package_ownership_uses_whole_segments():
    members = {"/members/1": "pkg"}
    def classify(path):
        return role({}, path, "outside_configured_instance_tree", members, set())
    assert classify("/members/1/body")["owner"] == "/members/1"
    assert classify("/members/10/body") == {"role": "unknown"}


def test_serialized_assignment_needs_active_output_and_empty_rhs():
    conn = {"port": {"name": "q", "direction": "Out"}, "expr": {
        "kind": "Assignment", "right": {"kind": "EmptyArgument"}, "left": {"kind": "NamedValue"}}}
    def check(active):
        return role({"c": conn}, "/c/expr", "serialized_output_port_adapter", {}, active)["role"]
    assert check({"/c"}) == "adapter"
    assert check(set()) == "unknown"
    conn["port"]["direction"] = "In"
    assert check({"/c"}) == "unknown"
    conn["port"]["direction"] = "Out"
    conn["expr"]["right"]["kind"] = "IntegerLiteral"
    assert check({"/c"}) == "unknown"


def test_control_needs_observed_iteration():
    ast = {"g": {"kind": "GenerateBlockArray", "members": [{"branchKind": "LoopIteration"}]}}
    def check(active):
        return role(ast, "/g/stopExpression/right", "elaboration_time_generate_control", {}, active)
    assert check(set()) == {"role": "unknown"}
    assert check({"/g/members/0"})["iterations"] == ["/g/members/0"]


def test_direct_reference_is_not_a_name_match_or_body_admission():
    from rtlprep.rq_exclusions import qualify

    decl = {"kind": "TypeAlias", "addr": 22, "name": "T"}
    body = [{"type": "22 pkg::T"}, {"type": "23 T"}, {"type": "22 other::T"},
            {"subroutine": "22 T"}, {"type": "22 T", "isUninstantiated": True}]
    ast = {"design": {"members": [{"kind": "CompilationUnit", "members": [
        {"kind": "Package", "name": "pkg", "members": [decl]}]}, {"kind": "Instance", "body": body}]}}
    p = "/design/members/0/members/0/members/0"
    result = {"items": {i: dict(role="package", owner=p, ast_path=p + suffix)
                        for i, suffix in enumerate(["", "/target"])}}
    qualify(ast, result)
    assert result["edges"] == [dict(path="/design/members/1/body/0", field="type", target=p)]
    assert result["relations"] == {"direct": 1, "inside_direct": 1}
    body.append({"addr": 22})
    qualify(ast, result)
    assert result["relations"] == {"unresolved": 2}


def test_context_cycle_shortest_distance_and_unreachable_member():
    from rtlprep.rq_exclusions import qualify

    members = [dict(kind="Parameter", addr=i, name=f"x{i}") for i in range(5)]
    members[0]["body"] = [{"symbol": "1 x1"}, {"symbol": "2 x2"}]
    members[1]["symbol"] = "2 x2"
    members[2]["symbol"] = "3 x3"
    members[3]["symbol"] = "0 x0"
    members[4]["symbol"] = "1 x1"
    ast = {"design": {"members": [{"kind": "CompilationUnit", "members": [
        {"kind": "Package", "name": "pkg", "members": members}]},
        {"kind": "Instance", "body": {"symbol": "0 x0"}}]}}
    paths = [f"/design/members/0/members/0/members/{i}" for i in range(5)]
    result = {"items": {p: dict(role="package", owner=p, ast_path=p) for p in paths}}
    qualify(ast, result, indirect=True)
    assert result["distance"] == dict(zip(paths[:4], [1, 2, 2, 3]))
    assert len(result["context"]) == 5
    assert result["relations"] == {"direct": 1, "indirect": 3, "unresolved": 1}
