"""Measure CVA6 and OpenTitan and qualify instance identity via two frontends."""
import argparse
from hashlib import sha256
import json
from os.path import commonpath
from pathlib import Path
import subprocess

from rtlprep.census_query import file_sha
from rtlprep.completeness import run as measure
from rtlprep.completeness_hierarchy import qualify, xml_instances
from rtlprep.manifest import load_design
from rtlprep.runner import common_verilator_args, run_command
from scripts.prepare_heldout_rtl_views import PRIM, REVISION, UNITS, check_sources
from scripts.run_cva6_compressed_decoder import TOP, UPSTREAM_COMMIT, WRAPPER, verify_pinned_sources

EXPECTED = {
    TOP: {TOP, f"{TOP}.decoder_i"},
    "prim_count": {"prim_count", "prim_count.gen_cnts[0].u_cnt_flop", "prim_count.gen_cnts[1].u_cnt_flop"},
}


def load(path):
    return json.loads(path.read_bytes())


def case(out, top, sources, includes, defines):
    out.mkdir()
    manifest = out / "design.json"
    manifest.write_text(json.dumps({"top": top, "sources": list(map(str, sources)),
                                    "include_dirs": list(map(str, includes)), "defines": defines}))
    design = load_design(manifest)
    root = Path(commonpath([p.parent for p in design.sources] + list(includes)))
    status, families = measure(design, root, out / "slang", 120)
    assert status == "passed", (top, status)
    version = subprocess.check_output(["verilator", "--version"], text=True, timeout=10).strip()
    assert version.startswith("Verilator 5.040 ")
    xml = out / "native.xml"
    compiled = run_command(["verilator", "--xml-only", "--xml-output", str(xml), "-Wno-fatal",
                            *common_verilator_args(design)], "verilator", out, 120)
    assert compiled["status"] == "passed"
    native = xml_instances(xml)
    assert set(native) == EXPECTED[top]
    if top == "prim_count":
        assert {x["module"] for x in native.values()} == {"prim_count", "prim_flop"}
    measured = load(out / "slang/completeness.json")
    index = load(out / "slang/rtl_index.json")
    result = qualify(measured, index, native, lambda s: Path(s).resolve().relative_to(root).as_posix())
    bad = {name: dict(row) for name, row in native.items()}
    key = next(x for x in bad if x != top)
    bad[key]["line"] += 1
    try:
        qualify(measured, index, bad, lambda s: Path(s).resolve().relative_to(root).as_posix())
    except ValueError as exc:
        assert "source mismatch" in str(exc)
    else:
        raise ValueError("Altered Verilator source site was accepted")
    return {**result, "configuration_id": measured["configuration_id"],
            "completeness_sha256": file_sha(out / "slang/completeness.json"),
            "xml_sha256": sha256(xml.read_bytes()).hexdigest(), "tool": version,
            "families": families, "negative_control": "altered_source_line_refused"}


def run(cva6, opentitan, out):
    cva6, opentitan, out = cva6.resolve(), opentitan.resolve(), out.resolve()
    if out.is_relative_to(cva6) or out.is_relative_to(opentitan):
        raise ValueError("use a new output directory outside the official RTL checkouts")
    sources, status = verify_pinned_sources(cva6)
    assert status == "verified_exact_commit"
    check_sources(opentitan)
    out.mkdir(parents=True)
    results = {
        "cva6_compressed_decoder": case(out / "cva6", TOP, [*sources, WRAPPER], [sources[0].parent], []),
        "opentitan_counter": case(out / "opentitan", "prim_count", [opentitan / name for name in UNITS["prim_count"][2]],
                                  [opentitan / PRIM], ["SYNTHESIS"]),
    }
    verify_pinned_sources(cva6)
    check_sources(opentitan)
    report = {"scope": "completeness_transfer_structural_instance_identity", "status": "passed",
              "revisions": {"cva6": UPSTREAM_COMMIT, "opentitan": REVISION}, "cases": results}
    (out / "summary.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("cva6", "opentitan", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    run(args.cva6, args.opentitan, args.out)
