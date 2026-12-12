"""Build the NBA snapshot from verified measurements and replay all pages over stdio."""
import argparse
import asyncio
from pathlib import Path
import sys

from rtlprep.census_query import file_sha
from rtlprep.completeness_delta import snapshot
from rtlprep.concat_coordinates import analyze as copies
from rtlprep.guard_pairs import analyze as guards
from rtlprep.index_domains import analyze as domains
from scripts.check_slice_writers import inputs, inventory, write_json


def build(root):
    records = []
    for path, analyze, count in [
        ("process-census/prim_count", inventory, 6), ("process-census/prim_packer", inventory, 11),
        ("nba-census", domains, 95), ("slice-writers", domains, 5),
        ("nba-concat", copies, 1), ("guard-pairs", guards, 4)
    ]:
        args = inputs(root / path / "slang")[:3]
        report = args[1]
        rows = snapshot(report)
        result = analyze(*args)
        assert len(result["items"]) == count
        pair_view = guards(*args) if path == "slice-writers" else result
        for site in result["items"]:
            key = site["id"]
            receipt = dict(site, configuration_id=report["configuration_id"], ast_sha256=report["ast_sha256"],
                           top=report["configuration"]["top"], population=report["reference_population_sha256"],
                           ast_path=rows[key]["ast_path"], kind="conditional_nba_destination",
                           premises=["explicit active NBA site", "if executed", "stable binary samples for guards and indices"],
                           limitations=["status refers to simple location only", "no event, priority or reachability inference"])
            if "pairs" in pair_view:
                receipt.update(guard=pair_view["guards"][key],
                               pairs=[p for p in pair_view["pairs"] if key in p["sites"]])
            records.append(receipt)
    return dict(schema="nba_coordinates_v1", items=records)


async def check(root, out):
    from mcp import Client, StdioServerParameters
    records = build(root)
    out.mkdir(parents=True)
    path = out / "coordinates.json"
    write_json(path, records)
    digest = file_sha(path)
    params = StdioServerParameters(command=sys.executable, args=[
        "-m", "rtlprep", "mcp", "--coordinate-snapshot", str(path), digest])
    replies = []
    async with Client(params) as client:
        for offset in range(0, 122, 8):
            reply = await client.call_tool("rtl_nba_coordinates", {"offset": offset})
            expected = dict(snapshot_sha256=digest, total=122, offset=offset, items=records["items"][offset:offset+8])
            assert not reply.is_error and reply.structured_content == expected
            replies.append(reply.structured_content)
        site = next(r for r in records["items"] if r.get("reason") == "unproven_packed_layout")
        args = dict(configuration_id=site["configuration_id"], site_id=site["id"])
        reply = await client.call_tool("rtl_nba_coordinates", args)
        assert reply.structured_content["items"] == [site]
        for patch in ({"configuration_id": "0"*64}, {"site_id": "0"*64}, {"limit": 17}):
            assert (await client.call_tool("rtl_nba_coordinates", {**args, **patch})).is_error
    write_json(out / "responses.json", replies)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    asyncio.run(asyncio.wait_for(check(**vars(parser.parse_args())), timeout=90))
