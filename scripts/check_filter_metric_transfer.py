"""Reconcile typed filter metrics over Python, the CLI and real MCP stdio."""
import argparse
import asyncio
import json
from pathlib import Path

from scripts.check_evidence_metric_parity import controls

FILTER = "opentitan-filter-pr290.json"
COMPONENT = "opentitan.prim_filter"
CASES = (
    (FILTER, f"{COMPONENT}.cycles2.ports", "observations", {}, "recorded", 330),
    (FILTER, f"{COMPONENT}.cycles3.ports", "observations", {}, "recorded", 782),
    (FILTER, f"{COMPONENT}.cycles4.ports", "observations", {}, "recorded", 1810),
    (FILTER, f"{COMPONENT}.cycles2.bypass-witness", "witnesses", {}, "recorded", 1),
    (FILTER, f"{COMPONENT}.cycles3.bypass-witness", "witnesses", {}, "recorded", 1),
    (FILTER, f"{COMPONENT}.cycles4.bypass-witness", "witnesses", {}, "recorded", 1),
    (FILTER, f"{COMPONENT}.cycles3.equivalence", "witnesses", {}, "metric_absent", None),
    (FILTER, f"{COMPONENT}.cycles3.ports", "async_latency", {}, "metric_absent", None),
    (FILTER, f"{COMPONENT}.cycles3.ports", "observations", {"revision": "0" * 40}, "guard_mismatch", None),
    (FILTER, f"{COMPONENT}.cycles3.ports", "observations", {"kind": "formal_proof"}, "guard_mismatch", None),
    (FILTER, f"{COMPONENT}.cycles3.ports", "observations", {"item_id": f"{COMPONENT}.cycles5.ports"}, "item_absent", None),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = asyncio.run(controls(CASES))
    with args.out.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
