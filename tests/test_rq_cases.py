import pytest
from rtlprep.rq_cases import compare_arm


def test_arm_checks_every_label_and_default():
    src = [dict(kind="IntegerLiteral", value=str(i)) for i in range(2)]
    dst = [dict(kind="literal", literal_kind="IntegerLiteral", value=str(i)) for i in range(2)]
    case = dict(expr=src[0], items=[dict(expressions=src)], condition="Normal", defaultCase={})
    guard = dict(kind="case", branch="item", labels=dst, comparison="Normal", selector=dst[0])
    path = "items/0/stmt/expr"
    assert compare_arm(case, path, guard, None)["labels"] == ["match", "match"]
    for change in [dict(labels=dst[::-1]), dict(labels=dst[:1]), dict(comparison="WildcardX"),
                   dict(selector=dst[1]), dict(branch="default")]:
        with pytest.raises(ValueError):
            compare_arm(case, path, dict(guard, **change), None)
    fallback = dict(guard, branch="default", labels=[])
    assert compare_arm(case, "defaultCase/expr", fallback, None)["arm"] == "default"
    for bad in ["items/00/stmt", "items/1/stmt", "items/0/expressions/0", "defaultCase2"]:
        with pytest.raises(ValueError):
            compare_arm(case, bad, guard, None)


def test_binary_dispatch_refuses_overlaps_and_preserves_no_default():
    from rtlprep.rq_case_domain import dispatch, Unsupported
    assert dispatch(2, [[2, 0], [1]], False) == [0, 1, 0, "unmatched"]
    assert dispatch(2, [[2, 0], [1]], True) == [0, 1, 0, "default"]
    for bad in [[[0], [0]], [[0, 0]], [[4]], [[-1]], [[True]], [[]]]:
        with pytest.raises(Unsupported):
            dispatch(2, bad, True)


def test_local_scalar_enum_requires_exact_alias_and_codes():
    from rtlprep.rq_case_domain import scalar_enum, Unsupported
    from rtlprep.rq_links import addresses
    values = [dict(kind="EnumValue", name=name, value=f"1'b{i}", addr=i+3)
              for i, name in enumerate(["Idle", "Run"])]
    enum = dict(kind="EnumType", name="e", addr=1, baseType="logic", members=values)
    alias = dict(kind="TypeAlias", name="e", addr=2, target="1 top.e")
    ast = {"inst": dict(body=dict(name="top", members=[enum, alias]))}

    def bind():
        return scalar_enum(ast, "/inst", "2 top.e", addresses(ast))

    assert bind()["codes"] == {"3 Idle": 0, "4 Run": 1}
    alias["target"] = "1 other.e"
    with pytest.raises(Unsupported):
        bind()
    alias["target"] = "1 top.e"
    values[0]["value"] = "1'b1"
    with pytest.raises(Unsupported):
        bind()


def test_repeated_if_checks_each_copy_and_keeps_missing():
    from rtlprep.rq_if_sites import guard_evidence

    expr = dict(kind="UnaryOp", op="LogicalNot", operand=dict(kind="NamedValue", symbol="1 q"))
    ast = dict(test=dict(conditions=[dict(expr=expr)]))
    rows, views = {}, []
    for i, branch in enumerate(["ifTrue", "ifFalse"]):
        loc = dict(view="graph", pointer=f"/expressions/items/{i}")
        rows[i] = dict(ast_path=f"/test/{branch}/expr", representation="represented", locators=[loc])
        output = dict(kind="unary", operator="LogicalNot", operand=dict(kind="signal", name="q", path="t.q"))
        views.append(dict(guards=[dict(kind="if", branch="else" if i else "then", expression=output)]))
    graph = dict(expressions=dict(items=views))

    def check():
        return guard_evidence(ast, graph, rows, [(0, 0), (1, 0)], "/test", "/test/conditions/0/expr",
                              lambda _: "t.q", {})

    assert [v["status"] for v in check().values()] == ["match", "match"]
    views[1]["guards"][0]["expression"]["operand"]["path"] = "other.q"
    with pytest.raises(ValueError):
        check()
    rows[1]["representation"] = "omitted"
    assert check()[1]["status"] == "missing"
