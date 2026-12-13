"""Check the four frozen RQ1 configurations without changing their scope."""
import sys
from collections import Counter
from pathlib import Path

from rtlprep.rq_exclusions import classify
from scripts.check_rq_population import CASES, CVA6, inputs, write_json

PACKAGES = {"prim_count_pkg": 6, "prim_util_pkg": 30, "riscv": 863,
            "build_config_pkg": 741, "cva6_config_pkg": 240, "config_pkg": 181}
PORTS = ["q_o", "q_o", "instr_o", "illegal_instr_o", "is_macro_instr_o",
         "is_compressed_o", "is_zcmt_instr_o"]


def check(reports, out, stage):
    out.mkdir(parents=True, exist_ok=True)
    packages, ports, loops = Counter(), Counter(), Counter()
    for top, (folder, _, size) in {**CASES, CVA6: ("completeness-transfer/cva6", None, 2629)}.items():
        ast, report, _, _ = inputs(reports / folder / "slang")
        assert report["configuration"]["top"] == top and len(report["items"]) == size
        result = classify(ast, report)
        items = result["items"]
        assert set(items) == {r["id"] for r in report["items"] if r["representation"] == "outside_scope"}
        for row in items.values():
            assert row["file_sha256"] and row["role"] != "unknown"
            if row["role"] == "package":
                packages[row["package"]] += 1
            elif row["role"] == "adapter":
                ports[row["port"]] += 1
            else:
                loops[top, len(row["iterations"]), row["field"]] += 1
        print(top, result["counts"])
        write_json(out / f"{top}.json", result)
    assert packages == PACKAGES and ports == Counter(PORTS)
    assert loops == Counter((top, n, field) for top, n in [
        ("prim_count", 2), ("cv32e40p_apu_disp", 3), ("cv32e40p_apu_disp", 2)]
        for field in ("initialExpression", "iterExpression", "stopExpression", "stopExpression"))


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]))
