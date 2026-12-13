"""Reconcile #359 controls and #348 unchecked sites on identical elaborations."""
import sys
from pathlib import Path

from scripts.check_rq_population import CASES, CVA6, inputs, load, write_json
from scripts.run_cva6_compressed_decoder import WRAPPER, verify_pinned_sources
from scripts.run_integral_conversion_chains import simulate_fixture

CONFIG = dict(zip("IS_XLEN64 FpPresent RVB RVZCB RVZCMP RVZCMT".split(), "001000", strict=True))


def simulate(out, root):
    files, revision = verify_pinned_sources(root)
    receipt, log = simulate_fixture(out.resolve(), WRAPPER, Path("tests/fixtures/rq_guard_tb.sv").resolve(),
                                    dependencies=files)
    assert [s for s in log.splitlines() if s.startswith(b"CONFIG ")] == [b"CONFIG 001000"]
    write_json(out / "config.json", dict(receipt, revision=revision, fields=CONFIG))


def check(reports, out, stage):
    from collections import Counter
    from rtlprep.rq_controls import controls
    out.mkdir(parents=True, exist_ok=True)
    for top, (folder, _, total) in {**CASES, CVA6: ("completeness-transfer/cva6", None, 2629)}.items():
        base = reports / folder / "slang"
        ast, report, index, _ = inputs(base)
        assert report["configuration"]["top"] == top and len(report["items"]) == total
        graph = load(base / "rtl_dependencies.json")
        before = load(reports / "rq-delta" / (top+".json"))
        linked = load(reports / "rq-linked-context" / (top+".json"))
        result = controls(ast, report, index, graph, before, linked)
        result["stage"] = stage
        fields = result["fields"]
        assert len(result["controls"]) == {CVA6: 37, "prim_packer": 3}.get(top, 0)
        if top == CVA6:
            assert sum(map(len, result["controls"].values())) == 105
            assert Counter(v["kind"] for v in fields.values()) == dict(MemberAccess=26, Conversion=15, RangeSelect=13)
            for value in fields.values():
                assert "refusal" not in value, value
                if value["kind"] == "MemberAccess":
                    assert value["parameter"] == "CVA6Cfg" and CONFIG[value["member"]] == value["value"]
                elif value["kind"] == "Conversion":
                    assert value["mode"] == "same_width"
        if stage >= 361:
            from rtlprep.rq_loop_order import attach_orders
            attach_orders(ast, report, index, result)
            if top == "prim_packer":
                assert len(result["orders"]) == 2, result["orders"]
                assert {(v["target"], v["default_line"], v["write_line"], bool(v["guard"]),
                         tuple(v["potential_order"])) for v in result["orders"].values()} == {
                    ("prim_packer.inmask_ones", 65, 67, False, tuple(range(32))),
                    ("prim_packer.lod_idx", 157, 160, True, tuple(range(31, -1, -1)))}
            else:
                assert not result["orders"]
        if stage >= 362:
            from rtlprep.rq_unchecked import inventory
            result["inventory"] = inventory(report, before, result)
            items = result["inventory"]["items"]
            assert (len(items), sum(v["link"] == "none" for v in items.values())) == {
                "prim_count": (46, 46), "prim_packer": (66, 64), "cv32e40p_apu_disp": (35, 35), CVA6: (121, 67)}[top]
        print(top, len(fields), len(result["controls"]))
        write_json(out / (top+".json"), result)


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]))
