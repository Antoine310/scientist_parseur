"""Reconcile expanded XML input aliases with Slang split witnesses."""
import argparse
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from rtlprep.completeness import run, write_json
from rtlprep.manifest import load_design
from rtlprep.runner import run_command

ROOT = Path(__file__).resolve().parents[1]
TOP = "array_bounds"


def check(out):
    out.mkdir(parents=True)
    source = ROOT / "tests/fixtures/array_bounds.sv"
    manifest = out / "manifest.json"
    write_json(manifest, {"top": TOP, "sources": [str(source)]})
    assert run(load_design(manifest), ROOT, out / "slang", 60, structural_details=True)[0] == "partial"
    xml = out / "flat.xml"
    assert run_command(["verilator", "-Wno-fatal", "--xml-only", "--flatten", "--xml-output",
                        str(xml), "--top", TOP, str(source)], "native", out, 60)["status"] == "passed"
    report = json.loads((out / "slang/completeness.json").read_bytes())
    assert report["view_errors"] == {"index": "unsupported_instance_array_identity", "graph": "index_unavailable"}
    facts = json.loads((out / "slang/rtl_structure.json").read_bytes())
    assert len(facts) == 8
    observed = sorted((f["path"] + ".d", f["split_bit"]) for f in facts.values() if "split_bit" in f)
    expected = sorted((f"{TOP}.{name}[{index}].d", j) for j in range(3)
                      for name, index in (("down", 3 + j), ("up", 4 - j)))
    root = ET.parse(xml)
    inputs = {}
    for assign in root.findall(".//contassign"):
        sel = assign.find("sel")
        if sel is not None:
            assert sel.attrib["widthConst"] == "1" and sel.find("varref").attrib["name"] == "data"
            key = assign.find("varref").attrib["name"]
            assert key not in inputs
            inputs[key] = int(sel.find("const").attrib["name"].split("'h")[1], 16)
    native = []
    for alias in root.findall(".//assignalias"):
        left, right = [v.attrib["name"] for v in alias.findall("varref")]
        if right.endswith(".d"):
            native.append((right, inputs[left]))
    assert sorted(native) == observed == expected
    write_json(out / "paths.json", {"xml_paths": sorted(native), "configuration_id": report["configuration_id"]})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    check(parser.parse_args().out)
