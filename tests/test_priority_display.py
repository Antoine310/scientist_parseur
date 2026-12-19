import pytest

from rtlprep.priority_display import display, expand, restore


def specimen():
    events = [dict(slot=1, iteration=None, index=0, tests=[], value="idle")]
    events += [dict(slot=9, iteration=i, index=0, tests=[f"hit[{i}]"], value=f"v[{i}]")
               for i in [3, 2, 1, 0]]
    return dict(instance="a", file="x.sv", configuration_id="cfg", population_sha256="pop",
                process=0, writes={"1": dict(span=[[0, 2, 1], [0, 2, 5]]),
                                   "9": dict(span=[[0, 9, 3], [0, 9, 9]])},
                targets=dict(y=dict(cells=1, width=8, events=events)))


def test_group_preserves_address_and_iteration_order():
    rule = specimen()
    text = display(rule)
    # First index happens to equal the constant target. A blind substitution
    # would invent different addresses. Keep 0 when factoring the selectors.
    assert '[0,3],0,["hit[@]"],"v[@]"' in text
    assert restore(text, rule)["y"] == rule["targets"]["y"]["events"]
    for row in rule["targets"]["y"]["events"][1:]:
        row["index"] = f'addr[{row["iteration"]}]'
    text = display(rule)
    assert '[0,3],"addr[@]",["hit[@]"],"v[@]"' in text
    assert restore(text, rule)["y"] == rule["targets"]["y"]["events"]


@pytest.mark.parametrize("old,new", [
    ("cfg", "foreign"), ("[9,3]", "[9,4]"), ("[0,3]", "[3,0]"), ("v[@]", "v[1]"),
    ("hit[@]", "!hit[@]"), ("[1,[", "[9,["), ("idle", "other"), ("1,8]", "1,7]")])
def test_changes_fail_closed(old, new):
    rule = specimen()
    for row in rule["targets"]["y"]["events"][1:]:
        row["index"] = "addr"
    text = display(rule)
    assert old in text
    with pytest.raises(ValueError):
        restore(text.replace(old, new), rule)


def test_bound_the_iteration_count_before_expanding():
    with pytest.raises(ValueError):
        expand([1, [1, 1], [0, 256], "@", [], "a"])


def test_fallback_if_constant_subscript_coincides_with_first_iteration():
    rule = specimen()
    for row in rule["targets"]["y"]["events"][1:]:
        row["tests"].append("fixed[0]")
    text = display(rule)
    assert "fixed[@]" not in text and text.count("fixed[0]") == 4
    assert restore(text, rule)["y"] == rule["targets"]["y"]["events"]
