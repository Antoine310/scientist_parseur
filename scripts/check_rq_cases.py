"""Compare case and if evidence on the fixed #362 inventory."""
import sys
from pathlib import Path

from rtlprep.rq_cases import case_report
from scripts.check_rq_population import CASES, CVA6, inputs, load, write_json

# Source lines, arm sizes and explicit default from the pinned RTL.
ARMS = {
    "prim_packer": {80: ("1111", True), 185: ("1111", True), 248: ("11", True)},
    CVA6: {51: ("111", True), 54: ("11111111", True), 154: ("1111", True),
           332: ("1111112", False), 422: ("211", False), 457: ("11111111", False),
           585: ("111111", True), 747: ("11111111", True)},
}


def check(reports, out, stage):
    out.mkdir(parents=True, exist_ok=True)
    for top, (folder, _, total) in {**CASES, CVA6: ("completeness-transfer/cva6", None, 2629)}.items():
        base = reports / folder / "slang"
        ast, report, index, _ = inputs(base)
        assert report["configuration"]["top"] == top and len(report["items"]) == total
        graph = load(base / "rtl_dependencies.json")
        prior = load(reports / "rq-unchecked" / (top+".json"))
        result = case_report(ast, report, index, graph, prior)
        result["stage"] = stage
        expected = ARMS.get(top, {})
        assert len(result["cases"]) == len(expected)
        for case in result["cases"].values():
            assert (case["comparison"], case["qualifier"]) == ("Normal", "Unique")
            assert ("".join(map(str, case["labels"])), case["default"]) == expected[case["line"]]
            arms = set(range(len(case["labels"])))
            if case["default"]:
                arms.add("default")
            assert {v["arm"] for v in case["links"].values()} == arms
        count = sum(len(c["links"]) for c in result["cases"].values())
        assert count == {"prim_packer": 26, CVA6: 246}.get(top, 0)
        if stage >= 364:
            from rtlprep.rq_case_domain import add_domains
            add_domains(ast, report, index, result)
            from scripts.check_rq_dispatch import tables
            tables(top, result["cases"])
        if stage >= 365:
            from rtlprep.rq_if_sites import attach_sites
            attach_sites(ast, report, index, graph, prior, result)
            assert result["counts"] == {
                "prim_count": dict(if_match=3),
                "prim_packer": dict(label=8, selector=2, if_match=4, incomplete=3),
                "cv32e40p_apu_disp": dict(if_match=6),
                CVA6: dict(label=22, selector=10, nested_case=7, if_match=4, if_partial=20)}[top]
            assert sorted(result["cases"][k]["line"] for k in result["root_cases"]) == {
                "prim_packer": [80, 185, 248], CVA6: [51]}.get(top, [])
            assert len(result["remaining"]) == {
                "prim_count": 43, "prim_packer": 47, "cv32e40p_apu_disp": 29, CVA6: 3}[top]
        print(top, len(result["cases"]), count)
        write_json(out / (top+".json"), result)


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]))
