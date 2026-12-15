"""Measure projections against unchanged, operator-selected Slang measurements."""
import argparse
from pathlib import Path

from rtlprep.rq_population import partition, reconcile
from scripts.check_conservation import CASES, inputs, load, write_json

CVA6 = "rtlprep_cva6_compressed_decoder"
EXPECTED = {CVA6: 474, "prim_count": 171, "prim_packer": 170, "cv32e40p_apu_disp": 194}


def check(reports, sources, out, stage):
    out.mkdir(parents=True, exist_ok=True)
    cases = dict(CASES)
    if stage >= 347:
        cases[CVA6] = ("completeness-transfer/cva6", None, 2629)
    for top, (folder, checkout, total) in cases.items():
        base = reports / folder / "slang"
        ast, report, index, _ = inputs(base)
        assert report["configuration"]["top"] == top
        assert len(report["items"]) == total
        result = partition(report)
        assert len(result["items"]) == EXPECTED[top]
        assert result["families"]["binary_operator"] == {CVA6: 20, "prim_count": 36, "prim_packer": 35, "cv32e40p_apu_disp": 81}[top]
        if stage >= 342:
            from rtlprep.rq_expressions import rhs
            graph = load(base / "rtl_dependencies.json")
            rhs(ast, report, index, graph, result, conditions=stage >= 343)
            assert any(x["status"] == "match" for x in result["items"].values())
            assert not any(x["status"] == "mismatch" for x in result["items"].values())
        if stage >= 343:
            from rtlprep.rq_control import conditionals
            conditionals(ast, report, index, graph, result)
            assert all(x["status"] != "mismatch" for x in result["items"].values())
            assert all(x["status"] != "match" for x in result["items"].values() if x["family"] == "conversion")
        if stage >= 344:
            from rtlprep.rq_control import processes
            processes(ast, report, index, graph, result)
            events = [x for x in result["items"].values() if x["family"] == "signal_event"]
            assert len(events) == {CVA6: 0, "cv32e40p_apu_disp": 4, "prim_packer": 6, "prim_count": 6}[top]
            assert all(x["status"] == "match" for x in events)
            assert all(x["status"] != "mismatch" for x in result["items"].values())
        if stage >= 345 and checkout is not None:
            import asyncio
            from scripts.discover_rq_source import probe
            task = probe(top, (sources / checkout).resolve(), base, report, blocks=stage >= 346)
            result["discovery"] = asyncio.run(asyncio.wait_for(task, timeout=60))
        if stage >= 348:
            from rtlprep.rq_population import delta
            before = partition(report) if top == CVA6 else load(reports / "rq-partition" / (top + ".json"))
            result["delta"] = delta(report, before, result)
            assert len(result["delta"]["changes"]) == {
                "prim_count": 125, "prim_packer": 104, "cv32e40p_apu_disp": 159, CVA6: 353}[top]
        reconcile(report, result)
        write_json(out / (top + ".json"), result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("reports", "sources", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("stage", type=int, choices=range(341, 349))
    check(**vars(parser.parse_args()))
