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
