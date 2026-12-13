"""Publish an offline snapshot and check the complete MCP transport."""
import asyncio
from pathlib import Path
import sys

from rtlprep.census_query import file_sha
from rtlprep.completeness import write_json
from rtlprep.completeness_reference import digest
from rtlprep.rq_delivery import build
from scripts.check_local_writers import load


async def replay(path, data):
    from mcp import Client, StdioServerParameters
    sha = file_sha(path)
    params = StdioServerParameters(command=sys.executable, args=[
        "-m", "rtlprep", "mcp", "--rq-snapshot", str(path), sha])
    received = {}
    async with Client(params) as client:
        for offset in range(0, len(data["items"]), 32):
            reply = await client.call_tool("rtl_rq_sites", dict(offset=offset, limit=32))
            assert not reply.is_error
            page = reply.structured_content
            assert page["snapshot_sha256"] == sha and page["offset"] == offset
            for item in page["items"]:
                key = item.pop("id")
                assert item.pop("file_sha256") == data["files"][item["source"]["file"]]
                assert key not in received and item == data["items"][key]
                received[key] = item
        assert received == data["items"]
        for key, arm in data["arms"].items():
            labels = []
            for offset in range(0, len(arm["labels"]), 16):
                reply = await client.call_tool("rtl_rq_case_labels", dict(arm_id=key, offset=offset))
                assert not reply.is_error and reply.structured_content["case_id"] == arm["case_id"]
                labels.extend(reply.structured_content["items"])
            assert labels == arm["labels"]
        for guard, link in data["links"].items():
            reply = await client.call_tool("rtl_rq_case_labels", dict(guard=guard, limit=1))
            assert not reply.is_error and reply.structured_content["arm_id"] == link["arm"]
        reply = await client.call_tool("rtl_rq_sites", dict(site_id="0"*64))
        assert reply.is_error
    return dict(snapshot_sha256=sha, sites=len(received), sites_sha256=digest(received),
                arms=len(data["arms"]), guards=len(data["links"]))


def check(root, out):
    data = build(*(load(root / name) for name in [
        "rq-cv32-core/slang/completeness.json", "rq-core-fields/fields.json",
        "rq-core-local/local.json", "rq-typed-recovery/typed.json", "rq-case-repair/cases.json"]))
    assert len(data["items"]) == 15617
    assert sum(t["fact"] is not None for t in data["items"].values()) == 9485
    out.mkdir(parents=True)
    path = out / "rq.json"
    write_json(path, data)
    receipt = asyncio.run(asyncio.wait_for(replay(path, data), timeout=180))
    write_json(out / "receipt.json", receipt)
    print(receipt)


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]))
