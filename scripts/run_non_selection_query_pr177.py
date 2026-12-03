"""Cross-check catalog answers through API, CLI and the real MCP stdio protocol."""
import argparse
import asyncio
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from rtlprep.census_query import file_sha
from rtlprep.mcp_data import ReadOnlyRtl
from rtlprep.non_selection_query import load_catalog, query_catalog
from scripts.rtl_fixtures import load_lock
from scripts.run_non_selection_literals_pr157 import load

ROOT = Path(__file__).resolve().parents[1]
TOOL = "rtl_non_selection_catalog"
SCENARIOS = {
    "core": [
        ({"status": "open", "limit": 3}, 162),
        ({"status": "open", "limit": 3, "offset": 3}, 162),
        ({"admitted_by": "173", "refused_by": "158", "limit": 5}, 32),
        ({"status": "open", "refused_by": "173"}, 4),
        ({"status": "open", "instance": "cv32e40p_core.id_stage_i.controller_i"}, 13),
        ({"ast_path": "/design/members/28/body/members/283/body/members/45/body/members/9/body/body/ifTrue/expr"}, 1),
    ],
    "alu": [
        ({"status": "open", "limit": 2}, 15),
        ({"admitted_by": "173", "refused_by": "158"}, 2),
        ({"status": "open", "offset": 999}, 15),
        ({"ast_path": "/design/members/not-observed"}, 0),
    ],
}


async def protocol(catalog, index, tests, *, absent_check):
    from mcp import Client, StdioServerParameters

    args = ["-m", "rtlprep", "mcp", "--index", str(index)]
    if absent_check:
        async with Client(StdioServerParameters(command=sys.executable, args=args)) as client:
            assert TOOL not in {t.name for t in (await client.list_tools()).tools}
    args += ["--non-selection-catalog", str(catalog)]
    async with Client(StdioServerParameters(command=sys.executable, args=args)) as client:
        manifest = next(t for t in (await client.list_tools()).tools if t.name == TOOL)
        assert set(manifest.input_schema["properties"]) == {
            "ast_path", "instance", "status", "admitted_by", "refused_by", "limit", "offset"}
        for query, answer in tests:
            response = await client.call_tool(TOOL, query)
            assert not response.is_error and response.structured_content == answer
        invalid = await client.call_tool(TOOL, {"limit": 101})
        assert invalid.is_error


def execute(out, catalog_summary, reference):
    out = out.resolve()
    if "official_sources" in out.parts or any(
        out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()
    ):
        raise ValueError("output cannot be inside official RTL")
    reference = reference.resolve()
    diag = load(reference)
    assert diag["status"] == "passed"
    paths = {"alu": reference.parent / "alu" / "rtl_index.json",
             "core": Path(diag["core_reference_report"]).resolve().parent / "static" / "rtl_index.json"}
    summary = load(catalog_summary)
    assert summary["status"] == "passed"
    results = {}
    for design, scenarios in SCENARIOS.items():
        case = summary["cases"][design]
        path = (catalog_summary.parent / case["detail_file"]).resolve()
        before = file_sha(path)
        assert before == case["detail_sha256"]
        parsed = load_catalog(path)
        assert parsed["input_sha256"] == case["input_sha256"]
        tests = []
        for query, expected_total in scenarios:
            result = query_catalog(parsed, **query)
            assert result["total"] == expected_total
            rows = []
            for row in parsed["items"]:
                if "ast_path" in query and row["ast_path"] != query["ast_path"]:
                    continue
                if "instance" in query and row["instance"] != query["instance"]:
                    continue
                if query.get("status") == "open" and row["admission"] is not None:
                    continue
                if query.get("admitted_by", row["admission"]) != row["admission"]:
                    continue
                if "refused_by" in query and query["refused_by"] not in [r["contract"] for r in row["refusals"]]:
                    continue
                rows.append(row)
            start, end = query.get("offset", 0), query.get("offset", 0) + query.get("limit", 20)
            assert rows[start:end] == result["items"] and len(rows) == expected_total
            assert result["next_offset"] == (end if end < expected_total else None)
            args = [sys.executable, "-m", "rtlprep", "non-selection-catalog", str(path)]
            for key, value in query.items():
                args.extend(("--" + key.replace("_", "-"), str(value)))
            assert json.loads(subprocess.check_output(args, text=True, timeout=30)) == result
            tests.append((query, result))
        index = paths[design]
        asyncio.run(asyncio.wait_for(protocol(path, index, tests, absent_check=design == "core"), timeout=90))
        other = paths["alu" if design == "core" else "core"]
        try:
            ReadOnlyRtl(index_file=other, non_selection_catalog_file=path)
        except ValueError as exc:
            assert "artefacts incompatibles" in str(exc)
        else:
            raise AssertionError("an incompatible index was accepted")
        assert file_sha(path) == before
        results[design] = {"catalog_sha256": before, "responses": tests}

    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    path = run / "summary.json"
    path.write_text(json.dumps({"status": "passed", "cases": results, "queries": 10}, indent=2), encoding="utf-8")
    print("PR177 passed summary:", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--catalog-summary", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    args = parser.parse_args()
    execute(args.out, args.catalog_summary, args.reference)
