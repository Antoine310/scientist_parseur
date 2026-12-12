"""Verify opt-in scientific evidence via the official MCP stdio protocol."""
import asyncio
from pathlib import Path
import sys


async def run():
    from mcp import Client, StdioServerParameters

    catalog = Path("evidence/main244.json").resolve()
    params = StdioServerParameters(command=sys.executable, args=[
        "-m", "rtlprep", "mcp", "--evidence-catalog", str(catalog),
    ])
    async with Client(params) as client:
        caps = await client.call_tool("rtl_capabilities", {})
        assert not caps.is_error and caps.structured_content["evidence_catalog_available"]
        masks = await client.call_tool("rtl_evidence_catalog", {"item_id": "cv32e40p.rvfi.memory-masks"})
        assert not masks.is_error
        row, = masks.structured_content["items"]
        assert row["verdict"] == "discrepant" and row["metrics"]["inversions"] == 36
        ras = await client.call_tool("rtl_evidence_catalog", {"design": "CVA6", "kind": "formal_proof"})
        assert not ras.is_error
        row, = ras.structured_content["items"]
        assert row["verdict"] == "proved" and row["provenance"]["pointer"] == "/tasks/ras_prove"
        missing = await client.call_tool("rtl_evidence_catalog", {"design": "CVA6", "item_id": "cv32e40p.rvfi.memory-masks"})
        assert not missing.is_error and missing.structured_content["total"] == 0
    for file, design, item_id, verdict in (
        ("cva6-decoder-heldout.json", "CVA6", "cva6.decoder.compressed-oracle", "observed"),
        ("axis-register-pr247.json", "verilog-axis", "verilog-axis.axis-register.skid-queue-safety", "proved"),
        ("opentitan-arbiters-pr280.json", "OpenTitan", "opentitan.prim_arbiter_ppc.n3.cursor", "proved"),
        ("opentitan-arbiters-pr280.json", "OpenTitan", "opentitan.prim_arbiter_ppc.n3.stall-witness", "witnessed"),
        ("opentitan-arbiters-pr280.json", "OpenTitan", "opentitan.prim_arbiter_fixed.n3.ports", "observed"),
        ("shared-cpu-memory-pr268.json", "CV32E40P", "cv32.memory-pr204.branch_taken-direct", "matched"),
        ("shared-cpu-memory-pr268.json", "CVA6", "cva6.memory-pr204.branch_taken-latency32", "matched"),
        ("shared-cpu-memory-pr268.json", "Ibex", "ibex.memory-pr204.branch_taken-latency32", "matched"),
        ("external-rtl-pr253.json", "verilog-axis", "priority-encoder.extremal-selection", "proved"),
        ("external-rtl-pr253.json", "wbuart32", "rxuart.error-recovery-strobes", "observed"),
    ):
        params = StdioServerParameters(command=sys.executable, args=[
            "-m", "rtlprep", "mcp", "--evidence-catalog", str(catalog.with_name(file)),
        ])
        async with Client(params) as client:
            response = await client.call_tool("rtl_evidence_catalog", {"design": design, "item_id": item_id})
            assert not response.is_error
            row, = response.structured_content["items"]
            assert row["verdict"] == verdict
    print("MCP_EVIDENCE_STDIO_PASSED")


if __name__ == "__main__":
    asyncio.run(run())
