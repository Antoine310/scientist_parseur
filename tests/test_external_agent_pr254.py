from pathlib import Path

from rtlprep.agent_campaign import CONDITIONS
from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import load_catalog, query_catalog
from scripts.prepare_external_agent_pr254 import SPEC, CATALOG, packet
from scripts.run_agent_calibration_pr250 import SPEC as CALIBRATION, load, summarize


def test_prepared_packets_hide_oracles_and_use_nested_evidence():
    spec = load(SPEC)
    for case in spec["cases"]:
        packets = [packet(case, ("raw", "index", ["receipt"]), mode, spec) for mode in CONDITIONS]
        assert [p["sources"] for p in packets] == [["raw"], ["raw", "index"], ["raw", "index", "receipt"]]
        assert all(p["question"] == case["question"] for p in packets)
        assert all(set(p).isdisjoint({"expected", "citations", "stratum"}) for p in packets)


def test_second_calibration_receipt_and_source_scoped_mcp_items():
    path = Path(__file__).resolve().parents[1] / "benchmarks/runs/agent-calibration-qwen3-pr254.json"
    receipt = load(path)
    assert receipt["spec_sha256"] == file_sha(CALIBRATION)
    assert summarize(load(CALIBRATION), receipt["completions"]) == receipt["result"]
    assert receipt["result"]["exact"] == 3 and not receipt["result"]["qualified"]

    loaded = load_catalog(CATALOG)
    proof, sweep = query_catalog(loaded, design="verilog-axis")["items"]
    uart, recovery = query_catalog(loaded, design="wbuart32")["items"]
    assert proof["verdict"] == "proved" and sweep["verdict"] == "observed"
    assert sweep["metrics"]["vectors"] == 600
    assert uart["metrics"]["samples"] == 6549 and recovery["metrics"]["profiles_with_both_strobes"] == 2
    assert proof["provenance"]["pointer"] == "/formal/prove"
    assert proof["subject"]["revision"] != uart["subject"]["revision"]
