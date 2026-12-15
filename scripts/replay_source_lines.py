"""Actual MCP transport check. The caller supplies authority independently."""
from hashlib import sha256
from pathlib import Path
import sys


def verify(reply, path, number, expected):
    if (reply["selected_line"] != number or Path(reply["file"]) != path
            or len(reply["lines"]) != 1 or reply["lines"][0]["line"] != number
            or sha256(reply["lines"][0]["text"].encode()).hexdigest() != expected):
        raise ValueError("MCP excerpt mismatch")


async def replay(result, design, root, index):
    from mcp import Client, StdioServerParameters
    params = StdioServerParameters(command=sys.executable, args=[
        "-m", "rtlprep", "mcp", "--index", str(index), "--manifest", str(design.manifest)])
    cache = {}
    async with Client(params) as client:
        for item in result["items"]:
            if item.get("source_line") != "verified":
                continue
            anchor = item["source"]
            key = name, number = anchor["file"], anchor["line"]
            path = root / name
            if key not in cache:
                args = dict(filename=path.name, line=number, radius=0)
                reply = await client.call_tool("rtl_source", args)
                if reply.is_error:
                    cache[key] = None
                else:
                    verify(reply.structured_content, path, number, item["line_sha256"])
                    cache[key] = reply.structured_content["source_snapshot_status"]
            item["mcp_line"] = "verified" if cache[key] is not None else "unavailable"
            item["server_source_status"] = cache[key]
        for name in ("absent_rq1.sv", "../absent_rq1.sv"):
            assert (await client.call_tool("rtl_source", dict(filename=name, line=1, radius=0))).is_error
    return len(cache)
