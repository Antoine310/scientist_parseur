import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.writer_decode_dispatch import arm, projected_counts, stable_input_receipts
from scripts.oracle_writer_decode_pairs_pr191 import projected_dispatch_counts
from scripts.run_writer_decode_dispatch_pr191 import verify_simulation


def leaf(name):
    return {"inputs": [{"signal": name}], "output_by_input_mask": "01"}


def test_overlapping_labels_never_select_a_projected_arm():
    assert arm([False, False]) == -1
    assert arm([False, True]) == 1
    assert arm([True, True]) is None


def test_true_initial_guard_bypasses_the_domain_of_the_first_case():
    names, counts = projected_counts(leaf("illegal"), [leaf("a"), leaf("b")], [leaf("a")])
    assert names == ["a", "b", "illegal"]
    assert counts[-2, 0] == 2  # both initial labels true is allowed when bypassed
    assert counts[0, 0] == 1  # now only one initial label can be true


def test_intervening_write_to_a_shared_port_is_refused():
    # A small malformed region, used to assert the guardrail on a raw AST.
    ast = {"owner": {"members": [{"kind": "Port", "direction": "In", "internalSymbol": "a"}]},
           "region": {"kind": "Assignment", "left": {"kind": "NamedValue", "symbol": "a"}}}
    with pytest.raises(Unsupported, match="dispatch_writes_shared_input"):
        stable_input_receipts(ast, "/region", "/owner/members/1", leaf("a"), [], [leaf("a")],
                              lambda expr: expr["symbol"])


def test_fixture_count_comparison_detects_a_changed_bucket():
    expected = projected_dispatch_counts()
    lines = [f"COUNTS {i} {j} {expected[-2 if i == 9 else i - 1, j - 1]}"
             for i in range(10) for j in range(5)]
    assert verify_simulation("\n".join(lines))["admissible_valuations"] == 429
    lines[-1] = "COUNTS 9 4 1"
    with pytest.raises(AssertionError):
        verify_simulation("\n".join(lines))
