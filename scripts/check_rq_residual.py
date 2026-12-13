"""Compare #365 sites against independently transcribed RTL expectations."""
from collections import Counter
import sys
from pathlib import Path
from rtlprep.rq_residual import analyze
from scripts.check_rq_population import CASES, CVA6, inputs, load, write_json

APU = "cv32e40p_apu_disp"
COUNTS = {"prim_count": 43, "prim_packer": 47, APU: 29, CVA6: 3}
PARAMS = {
    "prim_count": dict(Width=[2]*3, ResetValue=[0, 0, 3], EnableAlertTriggerSVA=[1], Saturate=[1],
                       PossibleActions=[15], NumCnt=[2], ResetValues=[12], k=[0, 1]),
    "prim_packer": dict(InW=[32], OutW=[32], HintByteData=[0], EnProtection=[0], Width=[64],
                        ConcatW=[96], PtrW=[7], IdxW=[5], OnesCntW=[6]),
    APU: dict(i=[0, 1, 2, 0, 1]),
}


def check(reports, out, stage):
    out.mkdir(parents=True, exist_ok=True)
    for top, (folder, _, total) in {**CASES, CVA6: ("completeness-transfer/cva6", None, 2629)}.items():
        ast, report, _, _ = inputs(reports / folder / "slang")
        assert report["configuration"]["top"] == top and len(report["items"]) == total
        baseline, previous = [load(reports / name / (top+".json")) for name in ("rq-unchecked", "rq-if-sites")]
        result = analyze(ast, report, baseline, previous, stage)
        assert len(result["sites"]) == COUNTS[top]
        params = [v for k, v in result["facts"].items() if result["sites"][k]["family"] == "parameter"]
        if top == CVA6:
            assert sorted(v["name"] for v in params) == ["CVA6Cfg", "SelectedCfg"]
            assert all(v["width"] == 17270 for v in params) and params[0]["hex"] == params[1]["hex"]
        else:
            assert Counter((v["name"], int(v["hex"], 16)) for v in params) == Counter(
                (name, value) for name, values in PARAMS[top].items() for value in values)
        print(top, len(result["facts"]), len(result["remaining"]), Counter(result["refusals"].values()))
        write_json(out / (top+".json"), result)


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]))
