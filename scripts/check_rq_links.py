"""Cross-check supplemental evidence on the fixed RQ1 residual identities."""
import sys
from pathlib import Path

from scripts.check_rq_population import CASES, CVA6, inputs, load, write_json

# Transcribed from the pinned riscv_pkg.sv, independently of Slang.
OPCODES = dict(zip("Load LoadFp OpImm OpImm32 Store StoreFp Op Lui Op32 Branch Jalr Jal".split(),
                   bytes.fromhex("03 07 13 1b 23 27 33 37 3b 63 67 6f"), strict=True))


def check(reports, sources, out, stage):
    from rtlprep.rq_links import supplement
    out.mkdir(parents=True, exist_ok=True)
    cases = {**CASES, CVA6: ("completeness-transfer/cva6", None, 2629)}
    for top, (folder, checkout, total) in cases.items():
        base = reports / folder / "slang"
        ast, report, index, _ = inputs(base)
        assert report["configuration"]["top"] == top and len(report["items"]) == total
        before = load(reports / "rq-change" / (top + ".json"))
        root = (sources / checkout).resolve() if checkout else None
        result = supplement(ast, report, before, stage, root)
        packages = [v for v in result["links"].values() if v["kind"] == "package"]
        assert len(packages) == (51 if top == CVA6 else 0)
        if top == CVA6:
            assert {v["parameter"] for v in packages} == {"Opcode"+name for name in OPCODES}
            for v in packages:
                assert v["package"] == "riscv"
                assert "".join(reversed(v["values_lsb_first"])) == format(OPCODES[v["parameter"][6:]], "07b")
        if stage >= 358:
            rows = [v for v in result["links"].values() if v["kind"] == "packed_row"]
            casts = [v for v in result["links"].values() if v["kind"] == "explicit_int"]
            assert len(rows) == (2 if top == "prim_count" else 0)
            assert {r["selector"]["value"]: r["values_lsb_first"] for r in rows} == (
                {0: ["0", "0"], 1: ["1", "1"]} if rows else {})
            assert sorted(v["line"] for v in casts) == ([82, 84, 283, 291] if top == "prim_packer" else [])
            assert all(v["lsb_first"] == list(range(7)) + [None]*25 for v in casts)
        print(top, len(result["links"]), len(result["residual"]))
        write_json(out / (top + ".json"), result)


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:4]), int(sys.argv[4]))
