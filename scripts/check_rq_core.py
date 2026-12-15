"""Reproduce the RQ1 structural and field comparison on the pinned integer core."""
from collections import Counter
from pathlib import Path
import sys

from rtlprep.completeness import run, write_json
from rtlprep.manifest import load_design
from rtlprep.rq_active import from_folder
from rtlprep.rq_core import compare
from scripts.check_local_writers import inputs, load
from scripts.cv32e40p_pr63 import COMMIT, blob_bytes
from scripts.cv32e40p_pr65 import CORE_PINS, MANIFEST, TOP, check_manifest
from scripts.run_cv32e40p_core_pr65 import check_config, expected_instances

POPULATION = "e28686ed525da69d78e6873dea028238c28ff5941a1e20505c98d0dab31b9eec"


def validate(folder):
    ast, report, index, _ = inputs(folder)
    config = check_config(ast)
    assert report["status"] == "passed" and report["reference_population_sha256"] == POPULATION
    assert len(index["instances"]) == 24
    assert {x["path"]: x["module"] for x in index["instances"]} == expected_instances()
    scope = from_folder(folder)
    assert scope["counts"] == dict(instance_tree=22676, control=111, adapter=358,
                                   declaration=155, lexical_context=444, unresolved=74)
    rows = {r["id"]: r for r in report["items"]}
    assert Counter(r["representation"] for r in rows.values()) == dict(
        represented=6707, partial=344, omitted=8, unassessed=15617, outside_scope=1142)
    result = compare(ast, report, load(folder / "rtl_structure.json"), scope)
    widths = result["checked_binding_widths"]
    assert len(widths) == 725 and sum(widths.values()) == 4816
    expected = []
    for i, line in enumerate((633, 643)):
        for delta, name, bit in [(0, "pc_set_o", None), (3, "jump_done", None), (4, "hwlp_dec_cnt_o", i)]:
            expected.append(("rtl/cv32e40p_controller.sv", line + delta, name, bit, 1, 1))
    for line, value in [(145, 4), (147, 7)]:
        expected.append(("rtl/cv32e40p_int_controller.sv", line, "irq_id_ctrl_o", None, 5, value))
    actual = [(rows[k]["source"]["file"], rows[k]["source"]["line"], t["target"], t["index"],
               t["width"], t["value"]) for k, t in result["omitted_literals"].items()]
    assert sorted(actual) == sorted(expected)
    write_json(folder.parent / "scope.json", scope)
    write_json(folder.parent / "comparison.json", dict(commit=COMMIT, parameters=config,
               reference_population_sha256=POPULATION, ast_sha256=report["ast_sha256"], **result))
    print(TOP, scope["counts"], len(widths), sum(widths.values()))


def check(root, out):
    if out.is_relative_to(root):
        raise ValueError("use a fresh directory outside the official checkout")
    for path, expected in CORE_PINS.items():
        if blob_bytes((root / path).read_bytes()) != expected:
            raise ValueError(f"unmatched source {path}")
    sources = check_manifest((root / MANIFEST).read_text())
    out.mkdir(parents=True)
    manifest = out / "design.json"
    write_json(manifest, dict(top=TOP, sources=[str(root / p) for p in sources],
                             include_dirs=[str(root / "rtl/include")]))
    status, _ = run(load_design(manifest), root, out / "slang", 120, structural_details=True)
    if status != "passed":
        raise ValueError(f"core measurement {status}")
    validate(out / "slang")


if __name__ == "__main__":
    check(*(Path(arg).resolve() for arg in sys.argv[1:]))
