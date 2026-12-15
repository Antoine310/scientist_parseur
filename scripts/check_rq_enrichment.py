"""Publish per-configuration RQ1 field supplements."""
import sys
from collections import Counter
from pathlib import Path

from rtlprep.rq_enrichment import enrich
from scripts.check_rq_population import CASES, CVA6, inputs, load, write_json

PARTIAL = {"prim_count": 99, "prim_packer": 73, "cv32e40p_apu_disp": 79, CVA6: 266}


def check(reports, baselines, out, stage):
    out.mkdir(parents=True, exist_ok=True)
    cases = dict(CASES)
    for top, (folder, _, total) in cases.items():
        base = reports / folder / "slang"
        ast, report, index, _ = inputs(base)
        assert report["configuration"]["top"] == top and len(report["items"]) == total
        graph = load(base / "rtl_dependencies.json")
        before = load(baselines / (top + ".json"))
        result = enrich(ast, report, index, graph, before, stage)
        assert len(result["affected"]) == PARTIAL[top]
        if stage >= 350:
            types = [x["types"] for x in result["facts"].values() if x["reason"] == "Conversion"]
            assert len(types) == {"prim_count": 7, "prim_packer": 34, "cv32e40p_apu_disp": 10}[top]
            assert all("width" in t for pair in types for t in pair.values())
        if stage >= 351:
            print(Counter(f["origins"].get("mode", "refused") for f in result["facts"].values() if "origins" in f))
        if stage >= 352:
            print(Counter(f["selection"].get("refusal", "fixed") for f in result["facts"].values() if "selection" in f))
        if stage >= 353:
            print(Counter(f["parameter"].get("refusal", "bound") for f in result["facts"].values() if "parameter" in f))
        print(top, Counter(x["reason"] for x in result["facts"].values()))
        write_json(out / (top + ".json"), result)


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:4]), int(sys.argv[4]))
