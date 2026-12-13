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


def check_indices(top, result):
    facts = result["facts"]
    expected = {
        "prim_count": ["gen_cnts[0]", "gen_cnts[1]"],
        APU: [f"gen_{kind}_deps[{i}]" for kind, n in (("read", 3), ("write", 2)) for i in range(n)],
    }.get(top, [])
    iterations = []
    for key, row in result["sites"].items():
        if row["family"] == "generate_iteration":
            iterations.append(facts[key]["iterations"][row["ast_path"]])
        if row["family"] in ("generate_loop", "genvar"):
            assert facts[key]["evidence"] == "generate_members"
    assert sorted(iterations) == sorted(expected)
    assert {v["scope"]: v["condition"] for v in facts.values() if "scope" in v} == {
        "prim_count": {"gen_up_cnt": 1, "gen_dn_cnt": 0},
        "prim_packer": {"g_pos_nodup": 1, "gen_mask_assert": 1}}.get(top, {})
    fixed = Counter()
    for key, row in result["sites"].items():
        if row["family"] != "element_select":
            continue
        v = facts[key]
        if top == "prim_packer":
            assert v["signal"] == "mask_i" and v["element_width"] == 1
            assert v["indices"] == v["offsets_lsb"] == {
                67: list(range(32)), 159: list(range(31, -1, -1))}[row["source"]["line"]]
        else:
            i, = v["indices"]
            stride = 2 if top == "prim_count" else 1
            assert v["element_width"] == stride and v["offsets_lsb"] == [stride*i]
            fixed[v["signal"], i] += 1
    assert fixed == {
        "prim_count": Counter((name, i) for name in ("cnt_d", "cnt_d_committed", "cnt_d_committed",
                                                     "ResetValues", "cnt_q") for i in range(2)),
        APU: Counter((f"{kind}_deps_{suffix}", i) for kind, n in (("read", 3), ("write", 2))
                     for suffix in ("req", "inflight", "waiting") for i in range(n)),
    }.get(top, {})


def check(reports, out, stage):
    out.mkdir(parents=True, exist_ok=True)
    for top, (folder, _, total) in {**CASES, CVA6: ("completeness-transfer/cva6", None, 2629)}.items():
        ast, report, _, _ = inputs(reports / folder / "slang")
        assert report["configuration"]["top"] == top and len(report["items"]) == total
        baseline, previous = [load(reports / name / (top+".json")) for name in ("rq-unchecked", "rq-if-sites")]
        provider = None
        if stage >= 368 and top == "prim_packer":
            from scripts.check_rq_vectors import vectors
            provider = vectors
        result = analyze(ast, report, baseline, previous, stage, provider)
        assert len(result["sites"]) == COUNTS[top]
        params = [v for k, v in result["facts"].items() if result["sites"][k]["family"] == "parameter"]
        if top == CVA6:
            assert sorted(v["name"] for v in params) == ["CVA6Cfg", "SelectedCfg"]
            assert all(v["width"] == 17270 for v in params) and params[0]["hex"] == params[1]["hex"]
        else:
            assert Counter((v["name"], int(v["hex"], 16)) for v in params) == Counter(
                (name, value) for name, values in PARAMS[top].items() for value in values)
        if stage >= 367:
            check_indices(top, result)
        if stage >= 368:
            from scripts.check_rq_vectors import validate
            if top == "prim_packer":
                validate(ast, result)
                assert [v["hex"] for v in result["facts"].values()
                        if v["evidence"] in ("call_result", "call_result_cast")] == ["5", "5"]
            if top == CVA6:
                call, = [v for v in result["facts"].values() if v["evidence"] == "call_result"]
                assert all((v["hex"], v["width"]) == (call["hex"], call["width"]) for v in params)
            assert not result["refusals"] and not result["remaining"]
            print(Counter(v["evidence"] for v in result["facts"].values()))
        print(top, len(result["facts"]), len(result["remaining"]), Counter(result["refusals"].values()))
        write_json(out / (top+".json"), result)


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]))
