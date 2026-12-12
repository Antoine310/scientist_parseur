"""Confront packed split words with the aliases and bus slices in flattened XML."""
import argparse
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from rtlprep.completeness import measure, run, write_json
from rtlprep.manifest import load_design
from rtlprep.runner import run_command

ROOT = Path(__file__).resolve().parents[1]


def check(out, width):
    out.mkdir(parents=True)
    source = ROOT / "tests/fixtures/array_words.sv"
    define = f"WORD_WIDTH={width}"
    manifest = out / "design.json"
    write_json(manifest, {"top": "array_words", "sources": [str(source)], "defines": [define]})
    static = out / "slang"
    assert run(load_design(manifest), ROOT, static, 60, structural_details=True)[0] == "partial"
    xml = out / "native.xml"
    assert run_command(["verilator", "-Wno-fatal", "--xml-only", "--flatten", "--xml-output", str(xml),
                        "--top", "array_words", "-D" + define, str(source)], "xml", out, 60)["status"] == "passed"
    root = ET.parse(xml)
    inputs = {}
    for assign in root.findall(".//contassign"):
        sel = assign.find("sel")
        if sel is not None:
            assert int(sel.attrib["widthConst"]) == width and sel.find("varref").attrib["name"] == "data"
            start = int(sel.find("const").attrib["name"].split("'h")[1], 16)
            key = assign.find("varref").attrib["name"]
            assert key not in inputs
            inputs[key] = list(range(start, start + width))
    native = []
    for alias in root.findall(".//assignalias"):
        left, right = [v.attrib["name"] for v in alias.findall("varref")]
        if right.endswith(".d"):
            native.append((right, inputs[left]))
    facts = json.loads((static / "rtl_structure.json").read_bytes())
    observed = [(f["path"] + "." + f["input_port"], f["split_bits_lsb_first"])
                for f in facts.values() if f.get("parent_signal") == "array_words.data"]
    expected = [(f"array_words.{name}[{i}].d", [width*j + k for k in range(width)])
                for j in range(3) for name, i in (("up", 4-j), ("down", 3+j))]
    assert sorted(native) == sorted(expected) == sorted(observed)
    ast = json.loads((static / "elaborated_ast.json").read_bytes())
    top, = [m for m in ast["design"]["members"] if m.get("name") == "array_words"]
    down, = [m for m in top["body"]["members"] if m.get("name") == "down"]
    expr = down["members"][1]["connections"][0]["expr"]
    expr["right"]["value"] = "1"
    expr["left"]["value"] = str(width)
    expr["type"] = f"logic[{width}:1]"
    _, views = measure(ast, "array_words", "negative", str, structural_details=True)
    assert all(".down" not in f["path"] for f in views["structure"].values())
    assert len(views["local_index"]["instances"]) == 4


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    folder = parser.parse_args().out
    for size in (2, 3):
        check(folder / str(size), size)
