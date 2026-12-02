"""Verify API, CLI and the real MCP stdio protocol on the same catalog."""
import argparse
import asyncio
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from rtlprep.census_query import file_sha
from rtlprep.omission_knowledge import load_catalog, query_catalog
from scripts.rtl_fixtures import load_lock

ROOT = Path(__file__).resolve().parents[1]


async def protocol(catalog, index, tests):
    from mcp import Client, StdioServerParameters

    args = ["-m", "rtlprep", "mcp", "--index", str(index)]
    tool = "rtl_omission_knowledge"
    async with Client(StdioServerParameters(command=sys.executable, args=args)) as client:
        assert tool not in {t.name for t in (await client.list_tools()).tools}
    args += ["--omission-knowledge", str(catalog)]
    async with Client(StdioServerParameters(command=sys.executable, args=args)) as client:
        manifest = next(t for t in (await client.list_tools()).tools if t.name == tool)
        assert set(manifest.input_schema["properties"]) == {
            "ast_path", "instance", "status", "include_native", "limit", "offset"}
        for kwargs, expected in tests:
            response = await client.call_tool(tool, kwargs)
            assert not response.is_error and response.structured_content == expected


def execute(out, catalog, index):
    out = out.resolve()
    if "official_sources" in out.parts or any(
        out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()
    ):
        raise ValueError("output cannot be inside official RTL")
    catalog, index = catalog.resolve(), index.resolve()
    before = file_sha(catalog)
    parsed = load_catalog(catalog)
    assert file_sha(index) == parsed["input_sha256"]["rtl_index.json"]
    target_path = next(r["receipt"]["ast_path"] for r in parsed["items"]
                       if r["evidence"]["status"] == "prior_positional_evidence")
    queries = [
        {"limit": 4, "offset": 0}, {"limit": 4, "offset": 4}, {"offset": 999},
        {"status": "binary_local_candidate"},
        {"status": "prior_positional_evidence", "include_native": True},
        {"ast_path": target_path, "include_native": True},
        {"ast_path": "/design/members/not-observed"},
    ]
    expected_totals = [18, 18, 18, 13, 5, 1, 0]
    tests = []
    for query, n in zip(queries, expected_totals):
        result = query_catalog(parsed, **query)
        assert result["total"] == n
        args = [sys.executable, "-m", "rtlprep", "omission-knowledge", str(catalog)]
        for key, value in query.items():
            args.append("--" + key.replace("_", "-"))
            if key != "include_native":
                args.append(str(value))
        actual = subprocess.check_output(args, timeout=30, text=True)
        assert json.loads(actual) == result
        tests.append((query, result))
    asyncio.run(asyncio.wait_for(protocol(catalog, index, tests), timeout=90))
    assert file_sha(catalog) == before
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out.resolve()))
    path = run / "summary.json"
    path.write_text(json.dumps({"status": "passed", "catalog_sha256": before, "responses": tests},
                               ensure_ascii=False, indent=2), encoding="utf-8")
    print("PR155 passed summary:", path)
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--catalog", type=Path, required=True)
    p.add_argument("--index", type=Path, required=True)
    a = p.parse_args()
    execute(a.out, a.catalog, a.index)
