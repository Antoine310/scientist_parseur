"""Paired transport costs and exhaustive inverse check over the official SDK."""
import asyncio
from collections import Counter
import json
from pathlib import Path
import sys

from rtlprep.census_query import file_sha
from rtlprep.completeness_reference import digest
from rtlprep.native_compact import compact, expand, LEGEND
from rtlprep.native_delivery import Delivery
from rtlprep.operator_lookup import encode
from rtlprep.raw_anchors import source_bytes
from scripts.check_rq_native_cost import pair, tokenizer


async def replay(path, view):
    from mcp import Client, StdioServerParameters
    params = StdioServerParameters(command=sys.executable, args=[
        "-m", "rtlprep", "mcp", "--native-snapshot", str(path), file_sha(path)])
    pages = 0
    async with Client(params) as client:
        for family, rows in view.by_family.items():
            for offset in range(0, len(rows), 64):
                args = dict(family=family, offset=offset, limit=64)
                result = await client.call_tool("rtl_native_compact", args)
                assert not result.is_error
                assert encode(expand(result.structured_content)) == encode(view.query(**args))
                pages += 1
        assert (await client.call_tool("rtl_native_compact", dict(family="assignment", limit=65))).is_error
    return pages


def measure(root, path, baseline, enc):
    sha = file_sha(path)
    assert sha == baseline["snapshot_sha256"]
    view = Delivery(path, sha)
    pages = asyncio.run(replay(path, view))
    totals, comparison = Counter(), Counter()
    files, samples = {}, []
    for row in view.data["items"]:
        reply = view.query(row["family"], row["instance"], row["slot"])
        assert encode(expand(compact(reply))) == encode(reply)
        if row["status"] != "physical":
            continue
        i = row["span"][0][0]
        if i not in files:
            name = view.data["files"][i]
            files[i] = source_bytes(root, name, view.data["checksums"][name]).split(b"\n")
        costs = {}
        for key, value in pair(reply, files[i]).items():
            if key.endswith("_body"):
                continue
            packed = compact(json.loads(value))
            assert encode(expand(packed)) == value
            costs[key] = len(enc.encode_ordinary(value.decode()))
            costs[key+"_compact"] = len(enc.encode_ordinary(encode(packed).decode()))
        totals.update(costs)
        diff = costs["structured_compact"]-costs["raw_compact"]
        comparison["more" if diff > 0 else "less" if diff < 0 else "equal"] += 1
        samples.append([row["instance"], row["slot"], costs])
    assert len(samples) == baseline["count"]
    for key in ("raw", "structured"):
        assert totals[key] == baseline["totals"][key+"_tokens"]
    return dict(snapshot_sha256=sha, pairs_sha256=digest(samples), pairs=len(samples),
                sites=len(view.by_site), pages=pages, tokenizer=baseline["tokenizer"],
                legend_tokens=len(enc.encode_ordinary(LEGEND)), totals=dict(totals), comparison=dict(comparison))


def check(cv32, cv64, delivery, costs, archive, out):
    out.mkdir(parents=True)
    enc = tokenizer(archive)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        result = measure(root, delivery/name, json.loads((costs/name).read_bytes()), enc)
        print(stem, result)
        (out/name).write_bytes(encode(result))


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
