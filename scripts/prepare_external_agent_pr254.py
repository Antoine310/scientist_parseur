"""Build source-bound packets for the paired external RTL campaign."""
import argparse
import asyncio
from hashlib import sha1
import json
from pathlib import Path
import sys

from rtlprep.agent_campaign import CONDITIONS, aggregate, require, schedule
from rtlprep.census_query import file_sha
from rtlprep.field_validation import run_suite
from rtlprep.mcp_data import ReadOnlyRtl
from scripts.run_agent_pilot_pr246 import dump, load
from scripts.run_priority_encoder_pr252 import ENTRY as ENCODER
from scripts.run_rxuart_pr253 import ENTRY as UART

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "benchmarks/agent_external_v1.json"
CATALOG = ROOT / "evidence/external-rtl-pr253.json"
DESIGNS = {
    "verilog-axis": ("priority_encoder", "rtl/priority_encoder.v", ENCODER, (34, 45), "rtl:encoder.ports"),
    "wbuart32": ("rxuart", "rtl/rxuart.v", UART, (125, 135), "rtl:uart.ports"),
}
INSTRUCTIONS = (
    "Use only the supplied sources. Return an object with answer and citations. "
    "Give a value of the requested type, or null when the sources do not establish it. "
    "Provide the citation IDs that support an answer; use [] to abstain."
)


async def published_evidence():
    from mcp import Client, StdioServerParameters

    params = StdioServerParameters(command=sys.executable, args=[
        "-m", "rtlprep", "mcp", "--evidence-catalog", str(CATALOG),
    ])
    exposed = {}
    async with Client(params) as client:
        for design, (_, _, entry, _, _) in DESIGNS.items():
            reply = await client.call_tool("rtl_evidence_catalog", {"design": design})
            require(not reply.is_error, "MCP catalog query")
            data = reply.structured_content
            require(data["catalog_sha256"] == file_sha(CATALOG)
                    and data["total"] == len(data["items"]) == 2, "catalog identity and inventory")
            require(all(row["subject"]["revision"] == entry["commit"] for row in data["items"]),
                    "evidence follows the source revision")
            exposed[design] = [{"citation_id": f"mcp:{row['id']}", "result": row} for row in data["items"]]
    return exposed


def packet(case, inputs, mode, spec):
    raw, index, evidence = inputs
    common = [raw]
    if mode != "raw":
        common.append(index)
    if mode == "mcp":
        common.extend(evidence)
    return {
        "id": case["id"], "design": case["design"], "question": case["question"],
        "answer_type": case["kind"], "instructions": INSTRUCTIONS,
        "input_token_cap": spec["input_token_cap"], "output_token_cap": spec["output_token_cap"],
        "sources": common,
    }


def prepare(sources, output):
    spec = load(SPEC)
    require(not output.exists(), "use a new packet directory")
    for design in DESIGNS:
        require(not output.resolve().is_relative_to((sources / design).resolve()), "output touches pinned sources")
    ids = {top for top, _, _, _, _ in DESIGNS.values()}
    audit = run_suite(load(ROOT / "benchmarks/unknown_designs_v1.json"), sources_root=sources,
                      output=output / "eda", selected=ids)
    require(audit["all_elaborated"], "slang must elaborate both pinned sources")
    evidence = asyncio.run(published_evidence())
    designs = {}
    for design, (top, relative, entry, lines, citation) in DESIGNS.items():
        path = sources / design / relative
        data = path.read_bytes()
        digest = sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        require(digest == entry["blobs"][relative], "raw source changed after elaboration")
        raw = {
            "citation_id": citation, "path": relative, "revision": entry["commit"],
            "blob_sha1": entry["blobs"][relative], "citation_lines": list(lines),
            "rtl": data.decode("utf-8"),
        }
        snapshot = ReadOnlyRtl(index_file=output / "eda" / top / "rtl_index.json")
        instance = snapshot.instance(top)
        index = {"citation_id": "index:ports", "top": top,
                 "ports": [{key: row[key] for key in ("name", "direction", "type")} for row in instance["ports"]]}
        designs[design] = raw, index, evidence[design]
    receipts = {}
    for case in spec["cases"]:
        receipts[case["id"]] = {}
        for mode in CONDITIONS:
            name = f"{case['id']}-{mode}.json"
            path = output / name
            dump(path, packet(case, designs[case["design"]], mode, spec))
            receipts[case["id"]][mode] = file_sha(path)
    dump(output / "receipt.json", {
        "spec_sha256": file_sha(SPEC), "catalog_sha256": file_sha(CATALOG),
        "schedule": schedule(spec["repetitions"]), "packets": receipts,
    })


def score_packets(output, submissions):
    spec = load(SPEC)
    receipt = load(output / "receipt.json")
    require(receipt["spec_sha256"] == file_sha(SPEC) and receipt["catalog_sha256"] == file_sha(CATALOG)
            and receipt["schedule"] == schedule(spec["repetitions"]), "campaign inputs changed")
    cases = {case["id"] for case in spec["cases"]}
    for row in submissions:
        require(row["case"] in cases and row["condition"] in CONDITIONS, "unknown packet")
        digest = receipt["packets"][row["case"]][row["condition"]]
        path = output / f"{row['case']}-{row['condition']}.json"
        require(file_sha(path) == digest == row["packet_sha256"], "packet identity mismatch")
    return aggregate(spec, submissions)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--sources-root", type=Path)
    choice.add_argument("--score-submissions", type=Path)
    args = parser.parse_args()
    if args.sources_root:
        prepare(args.sources_root.resolve(), args.out.resolve())
    else:
        print(json.dumps(score_packets(args.out, load(args.score_submissions)), indent=2))


if __name__ == "__main__":
    main()
