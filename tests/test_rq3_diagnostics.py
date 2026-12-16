import json

import pytest

from scripts.diagnose_rq3_local import compare, detail, locations


@pytest.mark.parametrize("lines, shift", [([7, 10], 0), ([6, 9], 1), ([17, 14], -7),
                                         ([1, 2], None), ([], None), ([7, 10, 11], None)])
def test_unique_translation(lines, shift):
    assert locations(lines, [7, 10], 14)["exact_translation"] == shift


def test_partition_and_refusals():
    assert locations([0, 1, 3, 5, 6], [1, 2, 5], 5) == dict(
        hits=2, outside=2, missing=1, extra_inside=1, exact_translation=None)
    with pytest.raises(ValueError, match="duplicate"):
        locations([1, 1], [1], 2)
    with pytest.raises(ValueError, match="evidence"):
        locations([], [3], 2)


@pytest.mark.parametrize("value,cause,outcome", [
    (0, "unknown_history", "asserted_unknown"), (None, "unknown_history", "abstained"),
    (2, "hold", "missed_unknown")])
def test_history(value, cause, outcome):
    row = dict(status="scored", missing_lines=[], extra_lines=[], nonexistent_lines=[],
               citations_exact=True, answer_exact=value is None, justification_exact=True)
    ref = dict(lines=3, evidence=[2], value=None)
    raw = json.dumps(dict(value=value, cause=cause, citations=[2]))
    result = detail(row, ref, raw)
    assert result["outcome"] == outcome
    assert result["inconsistent"] == (outcome == "asserted_unknown")
    with pytest.raises(ValueError, match="grade mismatch"):
        detail(dict(row, missing_lines=[2]), ref, raw)


def test_truncated_prefix_never_scored():
    assert detail({"status": "budget_exceeded"}, {}, '{"cause":"unknown_history"') == {
        "outcome": "truncated"}


def test_paired_cost_signed():
    block = {a: dict(input_tokens=n) for a, n in zip("ABC", [10, 12, 9])}
    assert compare(block) == {"B-A": 2, "C-B": -3, "C-A": -1}
    del block["B"]
    with pytest.raises(ValueError, match="triplet"):
        compare(block)
