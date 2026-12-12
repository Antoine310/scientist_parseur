"""Check indexed loop identities against native scope queries and fixture ports."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from rtlprep.analysis_budgets import read_ast
from rtlprep.capture_audit import audit_capture
from rtlprep.census_query import file_sha
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_integral_conversion_chains import ROOT, simulate_fixture

TOP = "generated_loop_instances"
FIXTURE = ROOT / f"tests/fixtures/{TOP}.sv"
BENCH = FIXTURE.with_stem(FIXTURE.stem + "_tb")
LEAVES = [("lane[4].direct.leaf", 4), ("lane[1].alternate.leaf", 7), ("lane[-2].direct.leaf", -2)]


def run(out):
    out = out.resolve()
    out.mkdir(parents=True)
    graph, index = extract(out / "static", TOP, [FIXTURE])
    paths = [TOP + "." + path for path, _ in LEAVES]
    assert [r["path"] for r in index["instances"]] == [TOP, *paths]
    assert all(r["parent"] == TOP for r in index["instances"][1:])
    expected_edges = sorted((path + ".data_o", path.rsplit(".", 2)[0] + ".mapped") for path in paths)
    assert sorted((e["source"], e["target"]) for e in graph["edges"] if e["kind"] == "port_output") == expected_edges
    ast = read_ast(out / "static/elaborated_ast.json")
    census = audit_capture(ast, index, graph)
    assert sorted(row["instance"] for row in census["items"]) == sorted([TOP] * 3 + paths)
    probed = []
    for i, (path, (_, delta)) in enumerate(zip(paths, LEAVES, strict=True)):
        native = out / f"scope-{i}.json"
        subprocess.run(["slang", "--quiet", "--top", TOP, "--ast-json-source-info", "--ast-json", str(native),
                        "--ast-json-scope", path, str(FIXTURE)], check=True, timeout=30)
        value = json.loads(native.read_bytes())
        assert value["kind"] == "Instance" and value["body"]["name"] == "generated_loop_leaf"
        param, = [v for v in value["body"]["members"] if v["kind"] == "Parameter" and v["name"] == "DELTA"]
        assert int(param["value"]) == delta
        probed.append({"path": path, "delta": delta, "scope_sha256": file_sha(native)})
    simulation, log = simulate_fixture(out, FIXTURE, BENCH)
    records = [tuple(int(word, 16) for word in s.split()[1:]) for s in log.splitlines() if s.startswith(b"GENLOOP ")]
    assert records == [(i, i ^ 0x47e) for i in range(4096)]
    report = {"scope": "exact_named_loop_instance_and_output_ports", "top": TOP, "instances": [TOP, *paths],
              "direct_census_sites": len(census["items"]), "links": expected_edges, "native_scope_probes": probed,
              "simulation": {**simulation, "vectors": len(records), "port_values": 3 * len(records),
                             "trace_sha256": sha256(log).hexdigest()}}
    (out / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
