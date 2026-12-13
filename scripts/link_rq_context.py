"""Fetch the declaration lines for each distinct direct process reference over MCP."""
import sys
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from rtlprep.rq_premises import direct_role
from scripts.discover_rq_source import authorize, window


async def retrieve(ast, contexts, top, root, base, config):
    from mcp import Client, StdioServerParameters
    cache, blocks = {}, {}
    with TemporaryDirectory() as tmp:
        design = authorize(Path(tmp) / "design.json", top, root, config)
        params = StdioServerParameters(command=sys.executable, args=[
            "-m", "rtlprep", "mcp", "--index", str(base / "rtl_index.json"),
            "--graph", str(base / "rtl_dependencies.json"), "--manifest", str(design.manifest)])
        async with Client(params) as client:
            for target, block in contexts.items():
                signals = {}
                for name, info in block["signals"].items():
                    source = info["source"]
                    key = (source["file"], source["line"])
                    if key not in cache:
                        cache[key] = await window(client, source, 0, design, root, config, include_lines=True)
                    token = re.escape(name.rsplit(".", 1)[-1])
                    if not re.search(rf"(?<![\w$]){token}(?![\w$])", cache[key]["lines"][0]["text"]):
                        raise ValueError("declaration token absent")
                    signals[name] = dict(anchor=cache[key], inside=info["inside"],
                                         roles={p: direct_role(ast, p) for p in info["uses"]})
                blocks[target] = dict(process=block["process"], signals=signals,
                                      unresolved=block["unresolved"])
    return blocks
