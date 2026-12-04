import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.writer_nested_case_guards import one_hot_dispatch
from scripts.oracle_writer_nested_case_pr189 import physical_observations
from scripts.run_writer_nested_case_pr189 import verify_observations


def example():
    return {
        "kind": "Case", "condition": "Normal",
        "expr": {"kind": "Conversion", "type": "logic", "constant": "1'b1",
                 "operand": {"kind": "IntegerLiteral", "type": "bit[0:0]", "value": "1'b1"}},
        "items": [{"expressions": [{"kind": "NamedValue", "type": "logic", "symbol": n}]} for n in ("a", "b")],
    }


def run(node):
    return one_hot_dispatch(node, "/design/members/0", 1, lambda e: e["symbol"], {"a": "logic", "b": "logic"})


def test_one_hot_domain_is_explicit_and_never_derived_from_unique():
    node = example()
    model = run(node)
    assert model["domain_assumption"] == "at_most_one_true_label"
    assert model["required_mask"] == 2 and model["labels"][1]["signal"] == "b"


def test_repeated_labels_are_refused():
    node = example()
    node["items"][1]["expressions"][0]["symbol"] = "a"
    with pytest.raises(Unsupported, match="writer_dispatch_aliasing_labels"):
        run(node)


def test_case_with_wildcard_or_runtime_selector_is_refused():
    node = example()
    node["condition"] = "Inside"
    with pytest.raises(Unsupported, match="writer_dispatch_requires_binary_one_selector"):
        run(node)
    node = example()
    node["expr"] = {"kind": "NamedValue", "type": "logic", "symbol": "a", "constant": "1'b1"}
    with pytest.raises(Unsupported, match="writer_dispatch_requires_binary_one_selector"):
        run(node)


def test_simulation_oracle_rejects_a_multi_label_pattern_or_wrong_state():
    rows = list(physical_observations())
    lines = ["FLUSH_WB " + " ".join(map(str, r)) for r in rows]
    assert verify_observations("\n".join(lines))["next_state_checks"] == 576
    for tampered in ([3, *rows[0][1:]], [*rows[0][:-1], 12]):
        mutant = list(lines)
        mutant[0] = "FLUSH_WB " + " ".join(map(str, tampered))
        with pytest.raises(AssertionError):
            verify_observations("\n".join(mutant))
