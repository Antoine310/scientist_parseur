"""Compare a resolved local register model with independent sampled port values."""
import argparse
import json
from pathlib import Path

from rtlprep.census_query import file_sha
from rtlprep.sampled_nba import reconcile
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_integral_conversion_chains import ROOT, simulate_fixture

TOP = "sampled_nba_paths"
TARGET = TOP + ".q"
PINS = ("clk_i", "rst_ni", "early", "late", "first_data", "second_data", "q")
FIXTURE = ROOT / f"tests/fixtures/{TOP}.sv"
BENCH = FIXTURE.with_stem(FIXTURE.stem + "_tb")


def decode(value):
    return {f"{TOP}.{name}": (int(value, 16) >> (6 - i)) & 1 for i, name in enumerate(PINS)}


def run(out):
    out = out.resolve()
    out.mkdir(parents=True)
    graph, index = extract(out / "static", TOP, [FIXTURE])
    simulation, log = simulate_fixture(out, FIXTURE, BENCH)
    records = [line.split()[1:] for line in log.splitlines() if line.startswith(b"NBA_PHASE ")]
    assert len(records) == 160
    samples = []
    for ordinal, (trial, phase, pre, post) in enumerate(records):
        assert (int(trial), int(phase)) == divmod(ordinal, 5)
        samples.append({"id": ordinal, "before": decode(pre), "after": decode(post)})
    binding = graph["register_flow"]
    report = reconcile(binding, index, TARGET, samples)
    priorities = 0
    for ordinal, (item, sample) in enumerate(zip(report["items"], samples, strict=True)):
        id, phase = divmod(ordinal, 5)
        initial = (id >> 4) & 1
        early, late, data_a, data_b = ((id >> bit) & 1 for bit in (3, 2, 1, 0))
        result = data_b if late else data_a if early else initial
        pre, post = ((initial, initial), (initial, result), (result, result), (result, 0), (0, 0))[phase]
        assert item["status"] == "matched_value" and (item["pre_q"], item["post_q"]) == (pre, post)
        assert tuple(sample["after"][f"{TOP}.{name}"] for name in PINS[2:6]) == (early, late, data_a, data_b)
        if phase == 1 and (early or late):
            assert item["modeled_last_write"]["source"]["line"] == (10 if late else 9)
            assert item["local_overwritten_orders"] == ([2] if early and late else [])
            priorities += early and late
        elif phase == 3:
            assert item["modeled_last_write"]["source"]["line"] == 7
        else:
            assert item["modeled_last_write"] is None
    assert priorities == 8
    negative = {"id":-1, "before": samples[0]["before"], "after": {
        **samples[0]["after"], f"{TOP}.clk_i": 1, f"{TOP}.rst_ni": 0,
    }}
    assert reconcile(binding, index, TARGET, [negative])["items"][0]["reason"] == "coincident_event_changes"
    mutated = {"id":-2, "before": samples[1]["before"],
               "after": {**samples[1]["after"], TARGET: 1 - samples[1]["after"][TARGET]}}
    try:
        reconcile(binding, index, TARGET, [mutated])
    except ValueError as exc:
        assert str(exc).startswith("observed_register_value_differs")
    else:
        raise ValueError("Accepted a mutated Q port sample")
    data = {"status": "passed", "vectors": 32, "phase_observations": len(records), "overlapping_guard_vectors": priorities,
            "trace_sha256": file_sha(out / "simulation.log"), "simulation": simulation,
            "negative_controls": ["coincident_event_changes", "mutated_q_refused"], "binding": binding,
            "phases": report}
    (out / "summary.json").write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
