"""Cross-check the catalogue through Python, CLI and the real MCP stdio protocol."""
import argparse
import asyncio
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from rtlprep.census_query import file_sha
from rtlprep.mcp_data import ReadOnlyRtl
from rtlprep.writer_pair_query import load_pair_catalog, query_pair_catalog
from scripts.oracle_writer_case_guards_pr182 import TARGET
from scripts.rtl_fixtures import load_lock
from scripts.run_non_selection_literals_pr157 import load

ROOT = Path(__file__).resolve().parents[1]
TOOL = "rtl_writer_pair_catalog"


async def protocol(catalog, index, checks, *, check_absent):
    from mcp import Client, StdioServerParameters

    args = ["-m", "rtlprep", "mcp", "--index", str(index)]
    if check_absent:
        async with Client(StdioServerParameters(command=sys.executable, args=args)) as client:
            assert TOOL not in {t.name for t in (await client.list_tools()).tools}
    args += ["--writer-pair-catalog", str(catalog)]
    async with Client(StdioServerParameters(command=sys.executable, args=args)) as client:
        tool = next(t for t in (await client.list_tools()).tools if t.name == TOOL)
        assert set(tool.input_schema["properties"]) == {"target", "ast_path", "status", "limit", "offset", "guard_status"}
        for query, answer in checks:
            got = await client.call_tool(TOOL, query)
            assert not got.is_error and got.structured_content == answer
        assert (await client.call_tool(TOOL, {"limit": 101})).is_error


def execute(out, summary_path, reference, *, core_open=94, core_qualified=22):
    out = out.resolve()
    if "official_sources" in out.parts or any(
        out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()
    ):
        raise ValueError("output cannot be inside official RTL")
    reference = reference.resolve()
    diagnostics = load(reference)
    assert diagnostics["status"] == "passed"
    core = Path(diagnostics["core_reference_report"]).resolve().parent
    indices = {"core": core / "static" / "rtl_index.json", "alu": reference.parent / "alu" / "rtl_index.json"}
    summary = load(summary_path)
    assert summary["status"] == "passed"
    cases = {}
    query_count = 0
    for design in ("core", "alu"):
        c = summary["cases"][design]
        p = summary_path.parent / c["detail_file"]
        catalog = load_pair_catalog(p)
        assert catalog["catalog_sha256"] == c["detail_sha256"]
        assert catalog["input_sha256"] == c["input_sha256"]
        queries = [
            ({"target": TARGET, "status": "unresolved", "limit": 3}, core_open),
            ({"status": "unresolved", "limit": 3, "offset": core_open - 1}, core_open),
            ({"status": "qualified_local", "limit": 2}, core_qualified),
            ({"status": "excluded_exact_elaboration", "limit": 2}, 86),
            ({"status": "not_evaluated_for_this_syntax", "limit": 2}, 2213),
            ({"ast_path": "/design/members/not-observed"}, 0),
        ] if design == "core" else [({"limit": 2}, 0), ({"status": "unresolved"}, 0)]
        if catalog["schema_version"] == 2:
            queries += [({"status": "unresolved", "guard_status": "model_witness", "limit": 2}, 36 if design == "core" else 0),
                        ({"guard_status": "incompatible_under_premises", "limit": 2}, 42 if design == "core" else 0)]
        query_count += len(queries)
        checks = []
        for query, total in queries:
            result = query_pair_catalog(catalog, **query)
            rows = []
            for row in catalog["items"]:
                if "target" in query and row["target"] != query["target"]:
                    continue
                if "status" in query and row["semantic_status"] != query["status"]:
                    continue
                if "guard_status" in query and row.get("guard_evidence", {}).get("status") != query["guard_status"]:
                    continue
                if "ast_path" in query and query["ast_path"] not in (row["first_ast_path"], row["second_ast_path"]):
                    continue
                rows.append(row)
            start = query.get("offset", 0)
            end = start + query.get("limit", 20)
            assert len(rows) == result["total"] == total and rows[start:end] == result["items"]
            assert result["next_offset"] == (end if end < total else None)
            args = [sys.executable, "-m", "rtlprep", "writer-pair-catalog", str(p)]
            for key, value in query.items():
                args.extend(("--" + key.replace("_", "-"), str(value)))
            assert json.loads(subprocess.check_output(args, text=True, timeout=30)) == result
            checks.append((query, result))
        asyncio.run(asyncio.wait_for(protocol(p, indices[design], checks, check_absent=design == "core"), timeout=90))
        other = indices["alu" if design == "core" else "core"]
        try:
            ReadOnlyRtl(index_file=other, writer_pair_catalog_file=p)
        except ValueError as exc:
            assert "artefacts incompatibles" in str(exc)
        else:
            raise AssertionError("an incompatible index was accepted")
        assert file_sha(p) == c["detail_sha256"]
        cases[design] = {"catalog_sha256": c["detail_sha256"], "responses": checks}
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    path = run / "summary.json"
    path.write_text(json.dumps({"status": "passed", "cases": cases, "queries": query_count}, indent=2), encoding="utf-8")
    print(path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("out", "catalog-summary", "reference"):
        parser.add_argument("--" + flag, type=Path, required=True)
    args = parser.parse_args()
    execute(args.out, args.catalog_summary.resolve(), args.reference.resolve())
