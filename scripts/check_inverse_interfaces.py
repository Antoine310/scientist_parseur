"""Cross-check inverse queries via the real CLI and read-only MCP stdio server."""
import asyncio
import json
import sys

from rtlprep.inverse_hierarchy import instances_of, structural_impact
from rtlprep.operator_lookup import encode
from scripts.audit_o8_access import call
from scripts.check_inverse_hierarchy import profiles


async def probe(path):
    from mcp import Client, StdioServerParameters

    index = json.loads(path.read_bytes())
    cli = [sys.executable, "-m", "rtlprep"]
    params = StdioServerParameters(command=sys.executable, args=[*cli[1:], "mcp", "--index", str(path)])
    counts = {}
    async with Client(params) as client:
        caps = await client.call_tool("rtl_capabilities", {})
        assert not caps.is_error and caps.structured_content["runs_eda"] is False
        normal = await client.call_tool("rtl_module", {"name": "store_bit"})
        assert not normal.is_error and "instances" in normal.structured_content
        for view, command, function in (("instances", "instances-of", instances_of),
                                        ("impact", "impact", structural_impact)):
            for name in ("store_bit", "ghost", "audit_top"):
                args = [*cli, "query", path, command, name, "--limit", "1"]
                opts = dict(name=name, view=view, limit=1)
                kwargs = dict(limit=1)
                if view == "impact":
                    args += ["--depth", "2"]
                    opts["depth"] = kwargs["depth"] = 2
                pages = 0
                while True:
                    expected = function(index, name, **kwargs)
                    result = await client.call_tool("rtl_module", opts)
                    assert not result.is_error, result
                    actual = json.loads(call(*args).stdout)
                    assert encode(actual) == encode(expected) == encode(result.structured_content)
                    pages += 1
                    if expected["next_offset"] is None:
                        break
                    offset, digest = expected["next_offset"], expected["snapshot_sha256"]
                    assert offset == pages <= expected["known"]
                    opts.update(offset=offset, snapshot_sha256=digest)
                    kwargs.update(offset=offset, snapshot=digest)
                    args = [*cli, "query", path, command, name, "--limit", "1",
                            "--offset", str(offset), "--snapshot", digest]
                    if view == "impact":
                        args += ["--depth", "2"]
                counts[view+"."+name] = pages
            bad = dict(name="store_bit", view=view, offset=1, snapshot_sha256="0"*64)
            assert (await client.call_tool("rtl_module", bad)).is_error
            failure = call(*cli, "query", path, command, "store_bit", "--offset", "1",
                           "--snapshot", "0"*64, status=2)
            assert "snapshot mismatch" in failure.stderr+failure.stdout
        assert (await client.call_tool("rtl_module", dict(name="store_bit", view="impact", depth=0))).is_error
    return counts


async def run():
    report = {}
    for extra, path, digest in profiles():
        report[extra] = dict(rtl_sha256=digest, pages=await probe(path))
    return report


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps(asyncio.run(run()), sort_keys=True))
