import json

import pytest

from scripts.q7_cases import CASES
from scripts.q7_score import score
from scripts.q7_verify import verify, vectors


def grade(value):
    return score(value, [2, None, 4], [[3, 4], [10, 11], [17]], 3)


def test_partial_information_and_citations():
    result = grade('{"answer":[2,null,4],"citations":[4,10,17]}')
    assert all(result[k] for k in ("correct", "outputs", "intermediates", "unknown_pattern"))
    result = grade('{"answer":[2,0,4],"citations":[4,10,17]}')
    assert result["outputs"] and not result["intermediates"] and not result["unknown_pattern"]
    result = grade('{"answer":[2,null,4],"citations":[3,10,99]}')
    assert result["exact"] and not result["correct"] and result["invalid_lines"] == [99]
    assert grade('{"abstain":true}') == dict(status="abstained", correct=False)


@pytest.mark.parametrize("bad", ['{"answer":[2,null,4],"citations":[4,4]}',
                                 '{"answer":[true,null,4],"citations":[]}',
                                 '{"answer":[2,null,4],"citations":[],"answer":[]}',
                                 '{"abstain":1}', '[]', 'not json'])
def test_invalid(bad):
    assert grade(bad)["status"] == "invalid"


def test_reject_mutated_trace():
    lines = []
    for family in CASES.values():
        for case in family:
            for rows in vectors(case):
                lines.extend(["OBS 0 0 0"]*len(rows))
    with pytest.raises(AssertionError):
        verify(lines)


def test_all_response_shapes():
    for family in CASES.values():
        for level, _, expected in family:
            stages = min(3, level)
            citations = list(range(1, stages+1))
            answer = json.dumps(dict(answer=expected, citations=citations))
            assert score(answer, expected, [[n] for n in citations], stages)["correct"]
