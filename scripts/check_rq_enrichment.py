"""Publish per-configuration RQ1 field supplements."""
import sys
from collections import Counter
from pathlib import Path

from rtlprep.rq_enrichment import enrich
from scripts.check_rq_population import CASES, CVA6, inputs, load, write_json

BLOCKS = {
    "err_q": "err_q err_d",
    "pos_q": "pos_q pos_d flush_done",
    "apu_lat": "apu_lat valid_req apu_lat_i",
    "addr_inflight": ("valid_inflight valid_waiting addr_inflight addr_waiting "
                      "valid_inflight_dn valid_waiting_dn addr_inflight_dn addr_waiting_dn"),
}

PARTIAL = {"prim_count": 99, "prim_packer": 73, "cv32e40p_apu_disp": 79, CVA6: 266}


def check(reports, baselines, out, stage, diagnoses=None):
    out.mkdir(parents=True, exist_ok=True)
    cases = dict(CASES)
    if stage >= 355:
        cases[CVA6] = ("completeness-transfer/cva6", None, 2629)
    for top, (folder, _, total) in cases.items():
        base = reports / folder / "slang"
        ast, report, index, _ = inputs(base)
        assert report["configuration"]["top"] == top and len(report["items"]) == total
        graph = load(base / "rtl_dependencies.json")
        before = load(baselines / (top + ".json"))
        result = enrich(ast, report, index, graph, before, stage)
        assert len(result["affected"]) == PARTIAL[top]
        if stage >= 350 and top != CVA6:
            types = [x["types"] for x in result["facts"].values() if x["reason"] == "Conversion"]
            assert len(types) == {"prim_count": 7, "prim_packer": 34, "cv32e40p_apu_disp": 10}[top]
            assert all("width" in t for pair in types for t in pair.values())
        if stage >= 351:
            print(Counter(f["origins"].get("mode", "refused") for f in result["facts"].values() if "origins" in f))
        if stage >= 352:
            print(Counter(f["selection"].get("refusal", "fixed") for f in result["facts"].values() if "selection" in f))
        if stage >= 353:
            print(Counter(f["parameter"].get("refusal", "bound") for f in result["facts"].values() if "parameter" in f))
        if stage >= 354 and top != CVA6:
            assert len(result["contexts"]) == (2 if top == "cv32e40p_apu_disp" else 1)
            for target, block in result["contexts"].items():
                expected = set(BLOCKS[target.split(".")[-1]].split()) | {"clk_i", "rst_ni"}
                assert {k.split(".")[-1] for k in block["signals"]} == expected
                assert not block["unresolved"]
                assert sum(s["inside"] for s in block["signals"].values()) == (2 if target == "prim_count.err_q" else 0)
                print(target, sum(s["inside"] for s in block["signals"].values()), len(expected))
        if top == CVA6:
            facts = result["facts"].values()
            assert Counter(x["reason"] for x in facts) == dict(RangeSelect=136, Conversion=40, reference=51, control=37)
            assert all("indices_lsb_first" in x["selection"] for x in facts if "selection" in x)
            assert Counter(x["origins"]["mode"] for x in facts if "origins" in x) == dict(same_width=37, truncate_msb=3)
            assert all("refusal" in x["parameter"] for x in facts if "parameter" in x)
        if stage >= 356:
            from rtlprep.rq_enrichment import changes
            diagnosis = load(diagnoses / (top + ".json")) if top != CVA6 else enrich(ast, report, index, graph, before, 349)
            result["delta"] = changes(before, diagnosis, result)
            counts = result["delta"]["counts"]
            assert (counts["supplemented"], counts["partial"]) == {
                "prim_count": (95, 4), "prim_packer": (54, 19), "cv32e40p_apu_disp": (79, 0), CVA6: (178, 88)}[top]
            print(top, result["delta"]["counts"])
        print(top, Counter(x["reason"] for x in result["facts"].values()))
        write_json(out / (top + ".json"), result)


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:4]), int(sys.argv[4]), *map(Path, sys.argv[5:]))
