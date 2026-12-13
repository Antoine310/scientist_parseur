"""Replay structural scope on the frozen corpus and two real elaborations."""
import sys
from pathlib import Path

from rtlprep.capture_omissions import at
from rtlprep.completeness import run
from rtlprep.manifest import load_design
from rtlprep.rq_active import from_folder, scope
from scripts.check_rq_population import CASES, CVA6, inputs, write_json

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {"prim_count": (281, 4, 2, 1, 0, 5), "prim_packer": (284, 0, 0, 1, 6, 23),
            "cv32e40p_apu_disp": (343, 8, 0, 0, 0, 0), CVA6: (599, 0, 5, 91, 999, 935)}
GROUPS = ("instance_tree", "control", "adapter", "declaration", "lexical_context", "unresolved")


def paired(out):
    for name, defines, expected in [
        ("a", [], {"A": 1, "BASE": 2, "lo_t": 3}),
        ("b", ["SELECT_B"], {"B": 1, "hi_t": 2}),
    ]:
        base = out / name
        base.mkdir(parents=True)
        manifest = base / "manifest.json"
        write_json(manifest, dict(top="rq_active", defines=defines,
                                  sources=[str(ROOT / "tests/fixtures/rq_active.sv")]))
        status, _ = run(load_design(manifest), ROOT, base / "slang", 30)
        assert status == "passed", status
        ast, report, _, _ = inputs(base / "slang")
        result = from_folder(base / "slang")
        assert sorted((at(ast, p)["name"], d) for p, d in result["distance"].items() if d) == sorted(expected.items())
        write_json(base / "scope.json", result)


def check(reports, out):
    out.mkdir(parents=True, exist_ok=True)
    for top, (folder, _, size) in {**CASES, CVA6: ("completeness-transfer/cva6", None, 2629)}.items():
        ast, report, _, _ = inputs(reports / folder / "slang")
        assert report["configuration"]["top"] == top
        result = scope(ast, report)
        assert len(result["items"]) == size
        assert result["counts"] == {k: v for k, v in zip(GROUPS, EXPECTED[top]) if v}
        enums = {at(ast, e["target"])["name"] for e in result["edges"] if e["target"] != e["owner"]}
        assert enums == ({"NOC_TYPE_AXI4_ATOP", "HPDCACHE_WT", "BHT", "ModeSv32", "ModeSv39",
                          "COPRO_NONE"} if top == CVA6 else set())
        print(top, result["counts"])
        write_json(out / f"{top}.json", result)
    paired(out)


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]))
