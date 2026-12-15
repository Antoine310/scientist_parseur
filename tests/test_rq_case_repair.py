import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.rq_case_repair import restore, complete_labels
from rtlprep.completeness_reference import digest


def literal(i):
    return dict(kind="IntegerLiteral", type="bit[7:0]", value=f"8'd{i}")


def shown(i):
    return dict(kind="literal", literal_kind="IntegerLiteral", value=f"8'd{i}")


def test_order_duplicates_and_refusals():
    nodes = [literal(i) for i in range(17)] + [literal(0)]
    prefix = [shown(i) for i in range(16)]
    assert [v["value"] for v in restore({}, nodes, prefix, {})] == list(range(17)) + [0]
    for wrong in (prefix[::-1], [], prefix + [shown(16), shown(0)]):
        with pytest.raises(Unsupported):
            restore({}, nodes, wrong, {})
    with pytest.raises(Unsupported):
        restore({}, nodes * 60, prefix, {})
    nodes[-1]["value"] = "8'bx"
    with pytest.raises(Unsupported):
        restore({}, nodes, prefix, {})


def test_enum_identity_and_cast_width():
    ast = dict(e=dict(kind="EnumValue", name="A", value="8'd42"))
    ref = dict(kind="NamedValue", symbol="12 A", type="11 p::e")
    node = dict(kind="Conversion", operand=ref, type="logic[7:0]")
    args = (ast, [literal(1), node], [shown(1)])
    assert restore(*args, {"12": ["/e"]})[1]["value"] == 42
    for refs in ({}, {"12": ["/e", "/other"]}):
        with pytest.raises(Unsupported):
            restore(*args, refs)
    node["type"] = "logic[6:0]"
    with pytest.raises(Unsupported):
        restore(*args, {"12": ["/e"]})


def test_changed_prefix_rejected():
    graph = dict(g=dict(kind="case", branch="item", comparison="Normal", labels=[shown(1)]))
    table = dict(links={"/g": dict(arm="a", prefix=1)},
                 arms={"a": dict(prefix_sha256=digest([shown(1)]), labels=[1, 2])})
    assert complete_labels(graph, table, "/g") == [1, 2]
    graph["g"]["labels"][0] = shown(2)
    with pytest.raises(Unsupported):
        complete_labels(graph, table, "/g")
