"""Replay every page through the official MCP SDK."""
import asyncio
from collections import Counter
from pathlib import Path
import sys

from rtlprep.census_query import file_sha
from rtlprep.native_delivery import build, MAX_BYTES
from rtlprep.operator_lookup import encode
from scripts.check_local_writers import load


async def replay(path, data):
    from mcp import Client, StdioServerParameters
    sha = file_sha(path)
    params = StdioServerParameters(command=sys.executable, args=[
        "-m", "rtlprep", "mcp", "--native-snapshot", str(path), sha])
    pages = 0
    async with Client(params) as client:
        for family in ("member_access", "assignment"):
            rows = [r for r in data["items"] if r["family"] == family]
            for offset in range(0, len(rows), 64):
                reply = await client.call_tool("rtl_native_sites", dict(family=family, offset=offset, limit=64))
                assert not reply.is_error
                page = reply.structured_content
                assert page["items"] == rows[offset:offset+64] and page["total"] == len(rows)
                assert page["snapshot_sha256"] == sha and page["offset"] == offset
                assert all(data["files"][int(k)] == v and page["checksums"][v] == data["checksums"][v]
                           for k, v in page["files"].items())
                pages += 1
            for row in (rows[0], rows[-1]):
                reply = await client.call_tool("rtl_native_sites", dict(
                    family=family, instance=row["instance"], slot=row["slot"]))
                assert not reply.is_error and reply.structured_content["items"] == [row]
        missing = await client.call_tool("rtl_native_sites", dict(family="assignment", instance="absent", slot=0))
        assert not missing.is_error and missing.structured_content["total"] == 0
        invalid = await client.call_tool("rtl_native_sites", dict(family="assignment", limit=65))
        assert invalid.is_error
    return dict(pages=pages, sha256=sha, counts=dict(Counter(r["status"] for r in data["items"])))


def check(cv32, cv64, reports, out):
    out.mkdir(parents=True)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        data = build(root, **{k: load(reports / ("rq-native-"+k) / name)
                              for k in ("census", "identifiers", "members", "writes", "bodies")})
        raw = encode(data)
        assert len(raw) <= MAX_BYTES
        path = out / name
        path.write_bytes(raw)
        summary = asyncio.run(replay(path, data))
        expected = (dict(field=10141, macro_field=123, physical=19644, expanded=278, refused=1849)
                    if stem == "cva6-rv64" else dict(field=42, physical=3800, refused=369))
        assert summary["counts"] == expected
        print(stem, summary)
        (out / (stem+"-replay.json")).write_bytes(encode(summary))


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
