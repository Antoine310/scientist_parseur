"""Reconcile the #375 typed residual using package widths and Slang folded tags."""
from collections import Counter
import re
import sys
from pathlib import Path

from rtlprep.capture_omissions import at
from rtlprep.completeness import write_json
from rtlprep.completeness_reference import digest
from rtlprep.rq_typed_recovery import recover
from scripts.check_local_writers import inputs, load
from scripts.check_rq_core import POPULATION

WIDTHS = dict(csr_num_e=12, PrivLvl_t=2, FS_t=2, x_debug_ver_e=4,
              fp_format_e=3, operation_e=4, int_format_e=2, alu_opcode_e=7)


def bits(raw):
    if "::" in raw:
        return WIDTHS[raw.split("::")[-1]]
    dims = re.findall(r"\[(\d+):(\d+)\]", raw)
    return abs(int(dims[0][0])-int(dims[0][1]))+1 if dims else 1


def check(folder, fields, local, out):
    ast, report, _, _ = inputs(folder)
    base, prior = load(fields), load(local)
    assert report["reference_population_sha256"] == POPULATION
    assert prior["baseline_sha256"] == digest(base) and base["ast"] == report["ast_sha256"]
    result = recover(ast, report, prior)
    rows = {r["id"]: r for r in report["items"]}
    counts = Counter(v["evidence"] for v in result["facts"].values())
    assert counts == dict(binary_positions=477, packed_element=423, packed_range=87)
    assert len(result["remaining"]) == 202
    for key, fact in result["facts"].items():
        node = at(ast, rows[key]["ast_path"])
        if node["kind"] == "Conversion":
            src, dst = bits(node["operand"]["type"]), bits(node["type"])
            assert src <= dst and fact["lsb_first"] == list(range(src)) + [None]*(dst-src)
        elif node["kind"] == "ElementSelect":
            sel = node["selector"]
            value = sel.get("constant", sel.get("value"))
            if value is None:
                value = at(ast, fact["declarations"][-1])["value"]
            assert fact["index"] == int(value)
            assert fact["stride"] == bits(node["type"])
            assert fact["offset"] == int(value)*bits(node["type"])
        else:
            left, right = (int(node[f]["constant"]) for f in ("left", "right"))
            assert fact["indices_lsb_first"] == list(range(right, left+1))
    out.mkdir(parents=True)
    write_json(out / "typed.json", result)
    print(counts)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
