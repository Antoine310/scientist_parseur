"""Build bounded process receipts offline, then compare them through real MCP stdio."""
import argparse
import asyncio
from pathlib import Path
import sys

from rtlprep.census_query import file_sha
from rtlprep.completeness import write_json
from rtlprep.completeness_delta import snapshot
from rtlprep.local_transition import bind
from rtlprep.local_writers import isolate
from scripts.check_count_edges import replay, table
from scripts.check_local_writers import inputs
from scripts.prepare_heldout_rtl_views import REVISION, UNITS, load


def build(census, writers, edges):
    result = []
    for top in UNITS:
        ast, report, index, flow = inputs(census / top / "slang")
        rows = snapshot(report)
        population = load(writers / (top + ".json"))
        if population != isolate(ast, report, index, flow):
            raise ValueError("unbound writer inventory")
        for record in population["items"]:
            def sites(keys):
                return [{"id": k, "source": rows[k]["source"], "ast_path": rows[k]["ast_path"]} for k in keys]

            item = {**record, "processes": sites(record["processes"]), "writes": sites(record["writes"]),
                    "configuration_id": report["configuration_id"], "population": population["population"],
                    "revision": REVISION, "ast_sha256": report["ast_sha256"],
                    "premises": ["default parameters", "SYNTHESIS", population["scope"]],
                    "limitations": ["no global proof", "no inference of writer execution"]}
            if record["target"] == "prim_count.err_q":
                data = load(edges / "edges.json")
                log = edges / "simulation.log"
                bound = bind(record, flow, index)
                observed = replay(log.read_bytes(), bound)
                if (data["writer"] != record or data["revision"] != REVISION
                        or data["configuration_id"] != item["configuration_id"]
                        or data["population"] != item["population"] or file_sha(log) != data["trace_sha256"]
                        or data["boundary_table"] != table(bound) or data["observations"] != observed):
                    raise ValueError("unbound event evidence")
                levels = sorted({r["pre_data"] for r in observed if r["phase"] in (1, 3)})
                if levels != [0] or levels != data["observed_data"]:
                    raise ValueError("changed nominal data domain")
                item["events"] = sites(record["events"])
                item["model"] = {"kind": "binary_boundary_table", "cases": len(data["boundary_table"]),
                                 "property": "negedge rst_ni clears, posedge clk_i loads err_d unless reset"}
                item["observation"] = {"kind": "settled_nominal_simulation", "samples": len(observed),
                                       "observed_capture_data": levels, "trace_sha256": data["trace_sha256"],
                                       "tool": data["simulation"]["tool"], "bench_sha256": data["simulation"]["bench_sha256"]}
                item["limitations"].append("constant zero indistinguishable on observed captures")
                item["premises"].append("isolated event transitions, stable sampled data")
            result.append(item)
    return {"schema": "local_process_receipts_v1", "items": result}


async def check(census, writers, edges, out):
    from mcp import Client, StdioServerParameters
    records = build(census, writers, edges)
    out.mkdir(parents=True)
    path = out / "processes.json"
    write_json(path, records)
    digest = file_sha(path)
    params = StdioServerParameters(command=sys.executable, args=[
        "-m", "rtlprep", "mcp", "--process-snapshot", str(path), digest])
    replies = []
    async with Client(params) as client:
        for record in records["items"]:
            args = {k: record[k] for k in ("configuration_id", "target")}
            reply = await client.call_tool("rtl_process_receipt", args)
            assert not reply.is_error and reply.structured_content == {"record": record, "snapshot_sha256": digest}
            replies.append(reply.structured_content)
        for patch in ({"configuration_id": "0"*64}, {"target": "absent"}):
            assert (await client.call_tool("rtl_process_receipt", {**args, **patch})).is_error
    assert len(replies) == 7
    write_json(out / "responses.json", replies)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("census", "writers", "edges", "out"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    asyncio.run(asyncio.wait_for(check(**vars(args)), timeout=60))
