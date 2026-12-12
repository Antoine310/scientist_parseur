"""Compare the CLI and real MCP results to archived metric query controls."""
import argparse
import asyncio
import json
from pathlib import Path
import subprocess
import sys

from rtlprep.evidence_catalog import load_catalog, read_metric
from scripts.run_evidence_representation_pilot import ROOT

CORE = "shared-cpu-memory-pr268.json"
ARBITERS = "opentitan-arbiters-pr280.json"
CASES = (
    (CORE, "cv32.memory-pr204.branch_taken-direct", "terminal_word", {}, "recorded", 17),
    (CORE, "ibex.memory-pr204.branch_taken-latency32", "configured_load_response_cycles", {}, "recorded", 32),
    (CORE, "cva6.memory-pr204.branch_taken-latency32", "retirement_cycles", {}, "metric_absent", None),
    (CORE, "cva6.memory-pr204.branch_taken-latency32", "terminal_word", {"scope": "different"}, "guard_mismatch", None),
    (ARBITERS, "opentitan.prim_arbiter_ppc.n5.ports", "grants", {}, "recorded", 14),
    (ARBITERS, "opentitan.prim_arbiter_ppc.n5.stall-witness", "witnesses", {}, "recorded", 1),
    (ARBITERS, "opentitan.prim_arbiter_ppc.n5.ports", "grants", {"kind": "formal_proof"}, "guard_mismatch", None),
    (ARBITERS, "opentitan.prim_arbiter_ppc.n5.ports", "grants", {"item_id": "absent.fixture"}, "item_absent", None),
)


async def controls(cases):
    from mcp import Client, StdioServerParameters

    results = []
    for name in dict.fromkeys(case[0] for case in cases):
        source = ROOT / "evidence" / name
        loaded = load_catalog(source)
        item_by_id = {item["id"]: item for item in loaded[0]["items"]}
        cli = [sys.executable, "-m", "rtlprep", "evidence-metric", str(source)]
        params = StdioServerParameters(command=sys.executable, args=[
            "-m", "rtlprep", "mcp", "--evidence-catalog", str(source),
        ])
        async with Client(params) as client:
            for file, key, metric, overrides, state, value in (case for case in cases if case[0] == name):
                item = item_by_id[key]
                query = {"item_id": key, "metric": metric, "kind": item["kind"], "scope": item["scope"],
                         "revision": item["subject"]["revision"], **overrides}
                expected = read_metric(loaded, **query)
                result = await client.call_tool("rtl_evidence_metric", query)
                flags = [part for field, argument in query.items() for part in ("--" + field.replace("_", "-"), argument)]
                direct = json.loads(subprocess.check_output([*cli, *flags], timeout=20))
                if (result.is_error or result.structured_content != expected or direct != expected
                        or (expected["state"], expected["value"]) != (state, value)):
                    raise ValueError(f"Evidence metric parity or oracle mismatch: {file}: {query}")
                if state in ("recorded", "metric_absent") and expected["evidence"]["provenance"] != item["provenance"]:
                    raise ValueError("Metric lost its source locator")
                results.append({"catalog": file, "response": expected})
    return {"scope": "metric_parity_python_cli_mcp", "queries": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    result = asyncio.run(controls(CASES))
    with args.out.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
