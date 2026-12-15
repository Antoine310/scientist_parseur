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
