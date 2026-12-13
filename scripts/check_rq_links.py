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
        result = supplement(ast, report, before, stage)
        packages = [v for v in result["links"].values() if v["kind"] == "package"]
        assert len(packages) == (51 if top == CVA6 else 0)
        if top == CVA6:
            assert {v["parameter"] for v in packages} == {"Opcode"+name for name in OPCODES}
            for v in packages:
                assert v["package"] == "riscv"
                assert "".join(reversed(v["values_lsb_first"])) == format(OPCODES[v["parameter"][6:]], "07b")
        print(top, len(result["links"]), len(result["residual"]))
        write_json(out / (top + ".json"), result)


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:4]), int(sys.argv[4]))
