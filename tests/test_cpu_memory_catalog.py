import asyncio
import json

import pytest

from rtlprep.evidence_catalog import load_catalog, query_catalog
from scripts.build_cpu_memory_catalog import DESIGNS, build, make_item
from scripts.oracle_core_memory_pr204 import PROGRAMS, interpret

PROVENANCE = {
    "repository": "Antoine310/scientist_parseur", "revision": "0" * 40, "run_id": 1,
    "artifact_id": 1, "archive_sha256": "1" * 64, "report": "boot.result.json",
    "report_sha256": "2" * 64,
}


@pytest.fixture
def catalog(tmp_path):
    """Synthetic locator metadata for the protocol check, with real oracle effects."""
    program = "branch_taken"
    effects, _ = interpret(PROGRAMS[program])
    entries = [
        make_item(design, f"{program}-{'direct' if delay is None else 'latency32'}",
                  (program, delay, effects), PROVENANCE)
        for design, delay in (("cv32", None), ("cva6", 32), ("ibex", 32))
    ]
    path = tmp_path / "memory-catalog.json"
    path.write_text(json.dumps({"schema_version": 1, "items": entries}))
    return path


def test_catalog_preserves_latency_scope_and_qualification(catalog):
    snapshot = load_catalog(catalog)
    data = query_catalog(snapshot, kind="trace_field_comparison")
    assert data["total"] == 3
    cv32, cva6, ibex = data["items"]
    assert "configured_load_response_cycles" not in cv32["metrics"]
    assert cva6["metrics"]["configured_load_response_cycles"] == ibex["metrics"]["configured_load_response_cycles"] == 32
    assert all(row["metrics"]["terminal_word"] == 17 and row["verdict"] == "matched" for row in data["items"])
    assert query_catalog(snapshot, kind="formal_proof")["total"] == 0


def test_mismatched_archive_digest_refused_before_replay(tmp_path):
    path = tmp_path / "wrong.zip"
    path.write_bytes(b"not the expected archive")
    metadata = {key: {k: PROVENANCE[k] for k in ("artifact_id", "run_id", "revision", "archive_sha256")}
                for key in DESIGNS}
    with pytest.raises(ValueError, match="external archive SHA256"):
        build(metadata, {1: path}, tmp_path)


def test_scoped_word_memory_receipt_over_mcp_stdio(catalog):
    mcp = pytest.importorskip("mcp")
    import sys

    async def consult():
        parameters = mcp.StdioServerParameters(
            command=sys.executable, args=["-m", "rtlprep", "mcp", "--evidence-catalog", str(catalog)]
        )
        async with mcp.Client(parameters) as client:
            response = await client.call_tool(
                "rtl_evidence_catalog", {"design": "Ibex", "kind": "trace_field_comparison"}
            )
            assert not response.is_error
            row, = response.structured_content["items"]
            assert row["provenance"]["pointer"] == "/cases/branch_taken-latency32"
            assert row["metrics"]["terminal_word"] == 17
            refused = await client.call_tool("rtl_evidence_catalog", {"design": "Ibex", "kind": "formal_proof"})
            assert not refused.is_error and refused.structured_content["total"] == 0

    asyncio.run(consult())
