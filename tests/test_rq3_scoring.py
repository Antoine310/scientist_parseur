"""Fixed public examples and adversarial mutations, no model calls."""
import json
from hashlib import sha256
from pathlib import Path
from itertools import product

import pytest

from scripts.rtlprep_pilot import generate
from scripts.score_rq3_pilot import evaluate


@pytest.fixture
def oracle(tmp_path):
    # Rebuild the pinned reports from hand tabulated values, without EDA in unit CI.
    refs = {}
    for width, last in product((4, 8), (False, True)):
        name = f"w{width}-{int(last)}"
        public, answers = generate(tmp_path/name, width, last)
        add = [1, 3, 0, {4: 14, 8: 254}[width]]
        observed = [5]*4 + [0]*4 + add + ([0]*4 if last else add) + [0]*17
        report = dict(pilot_only=True, public=public, oracle=answers,
                      observations=observed, verilator="5.040")
        (tmp_path/f"{name}.json").write_text(json.dumps(report, sort_keys=True))
        refs[name] = public["source_sha256"]
    return tmp_path, refs


def trial(oracle, v="w4-1", q="B", c="A", **changes):
    load = {"w4-0": 11, "w8-0": 11, "w4-1": 10, "w8-1": 10}[v]
    value, cause, writes, trace = {
        "A": (0, "load", [load], [15 if v.startswith("w4") else 255, 0, 0]),
        "B": (0 if load == 10 else 3, "clear" if load == 10 else "load", [10, 11], [2, 3, 3]),
        "C": (5, "hold", [], None),
        "D": (None, "unknown_history", [], None),
    }[q]
    lines = [11, 10, 8, 7] + ([6, 5, 4] if q in "AB" else [])
    answer = dict(cause=cause, writes=writes, value=value, load_trace=trace, citations=lines)
    answer.update(changes)
    return dict(variant=v, question=q, condition=c, source_sha256=oracle[1][v],
                status="response", raw=json.dumps(answer))


def score(oracle, trials):
    return evaluate(oracle[0], json.dumps(trials).encode())


def test_complete_paired_block(oracle):
    trials = [trial(oracle, v, q, c) for v, q, c in product(oracle[1], "ABCD", "ABC")]
    result = score(oracle, trials)
    assert result["rows"] == score(oracle, trials[::-1])["rows"]
    assert len(result["rows"]) == 48
    assert result["response_contract_sha256"] == sha256(Path("docs/rq3-response.md").read_bytes()).hexdigest()
    for condition in result["conditions"].values():
        assert condition["statuses"] == {"scored": 16}
        assert condition["expected_abstentions"] == condition["justified_abstentions"] == 4
        assert set(condition["successes"].values()) == {16}


@pytest.mark.parametrize("changes,metric", [
    ({"cause": "reset"}, "cause_exact"), ({"writes": [11, 10]}, "writes_exact"),
    ({"load_trace": [2, 3, 0]}, "load_trace_exact"), ({"value": 3}, "answer_exact"),
    ({"citations": [7, 8, 10, 11]}, "citations_exact")])
def test_one_wrong_component(oracle, changes, metric):
    totals = score(oracle, [trial(oracle, **changes)])["conditions"]["A"]["successes"]
    assert totals[metric] == totals["joint"] == 0
    assert totals["answer_exact"] == (metric != "answer_exact")
    assert totals["justification_exact"] == (metric in {"answer_exact", "citations_exact"})


def test_extra_citation_vs_invented_and_abstention(oracle):
    result = score(oracle, [
        trial(oracle, q="A", value=None), trial(oracle, q="B", c="B", cause="load"),
        trial(oracle, q="C", citations=[2, 7, 10, 11, 99]),
        trial(oracle, q="D", value=5), trial(oracle, q="D", c="C", cause="hold")])
    row, = [r for r in result["rows"] if r.get("extra_lines")]
    assert (row["missing_lines"], row["extra_lines"], row["nonexistent_lines"]) == ([8], [2, 99], [99])
    a, b, c = result["conditions"].values()
    assert a["unnecessary_abstentions"] == a["unjustified_values"] == 1
    assert b["successes"]["answer_exact"] == c["successes"]["answer_exact"] == 1
    assert c["justified_abstentions"] == 0


def test_transport_and_malformed_outputs(oracle):
    errors = ["timeout", "integration_error", "budget_exceeded", "service_refusal"]
    trials = [dict(trial(oracle, q=q), status=s, raw=None) for q, s in zip("ABCD", errors)]
    trials.extend(dict(trial(oracle, q=q, c="B"), raw=raw)
                  for q, raw in zip("ABCD", ["", '{"value":0,"value":1}', "NaN", "null"]))
    trials.extend(trial(oracle, q=q, c="C", **mutation) for q, mutation in zip("ABCD", [
        {"value": False}, {"writes": [True]}, {"load_trace": [0.0, 1, 1]}, {"citations": [7, 7]}]))
    a, b, c = score(oracle, trials)["conditions"].values()
    assert a["statuses"] == {**dict.fromkeys(errors, 1), "missing": 12}
    assert b["statuses"] == dict(missing=12, invalid_json=3, invalid_schema=1)
    assert c["statuses"] == dict(missing=12, invalid_schema=4)
    for arm in (a, b, c):
        assert sum(arm["statuses"].values()) == arm["planned"] == 16
        assert sum(arm["successes"].values()) == arm["justified_abstentions"] == 0


def test_reject_contamination_and_drift(oracle):
    t = trial(oracle)
    for invalid in [[t, t], [dict(t, condition="X")], [dict(t, source_sha256=oracle[1]["w8-1"])],
                    [dict(t, status="timeout")], [dict(t, oracle=5)]]:
        with pytest.raises(ValueError):
            score(oracle, invalid)
    (oracle[0]/"w4-0.json").write_text("{}")
    with pytest.raises(ValueError, match="unrecognized"):
        score(oracle, [])
