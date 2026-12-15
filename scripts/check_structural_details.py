"""Cross-check opt-in structure against hand-enumerated source wiring."""
import argparse
from xml.etree import ElementTree as ET
from pathlib import Path

from rtlprep.capture_omissions import at
from rtlprep.completeness import measure, write_json
from rtlprep.completeness_delta import compare
from rtlprep.manifest import load_design
from os.path import commonpath
from scripts.run_completeness_transfer import TOP, load


def port_map(report, facts):
    items = {x["id"]: x for x in report["items"]}
    result = {}
    for key, fact in facts.items():
        row = items[key]
        if row["family"] != "connection":
            continue
        decl = items[fact["declaration_id"]]
        assert decl["family"] == "port" and decl["instance_ast_path"] == row["instance_ast_path"]
        assert row["representation"] == "represented" and row["semantic_fidelity"]["status"] == "not_assessed"
        actual = [(b["signal"], tuple(b["outer_packed_indices"]), b["bit"]) if b["kind"] == "bit"
                  else b["value"] for b in fact.get("actual_lsb_first", [])]
        pair = fact["instance"], fact["port"]
        assert pair not in result
        result[pair] = fact["direction"], fact["formal_bits_lsb_first"], actual
    return result


def expected(top):
    result = {}
    if top == TOP:
        for port in ("instr_i", "instr_o", "illegal_instr_o", "is_macro_instr_o", "is_compressed_o", "is_zcmt_instr_o"):
            bits = list(range(32)) if port.startswith("instr_") else [0]
            result[top + ".decoder_i", port] = ("In" if port == "instr_i" else "Out",
                                               bits, [(top + "." + port, (), i) for i in bits])
    else:
        assert top == "prim_count"
        for k in (0, 1):
            scope = f"prim_count.gen_cnts[{k}]"
            inst = scope + ".u_cnt_flop"
            for port in ("clk_i", "rst_ni"):
                result[inst, port] = "In", [0], [("prim_count." + port, (), 0)]
            result[inst, "d_i"] = "In", [0, 1], [("prim_count.cnt_d_committed", (k,), i) for i in (0, 1)]
            result[inst, "q_o"] = "Out", [0, 1], [(scope + ".cnt_unforced_q", (), i) for i in (0, 1)]
    return result


def scope_paths(xml, top, facts, expected_paths):
    module, = ET.parse(xml).findall(f"./netlist/module[@origName='{top}']")
    native = []

    def descend(node, path):
        for block in node.findall("begin[@name]"):
            child = path + "." + block.attrib["name"]
            native.append(child)
            descend(block, child)

    descend(module, top)
    observed = [f["path"] for f in facts.values() if f.get("owner") == top]
    assert sorted(observed) == sorted(native) == sorted(top + "." + p for p in expected_paths)
    return sorted(native)


def check(directory):
    design = load_design(directory / "design.json")
    root = Path(commonpath([p.parent for p in design.sources] + list(design.includes)))
    before = load(directory / "slang/completeness.json")
    ast = load(directory / "slang/elaborated_ast.json")
    after, views = measure(ast, design.top, before["configuration_id"],
                           lambda s: Path(s).resolve().relative_to(root).as_posix(), structural_details=True)
    after.update({k: before[k] for k in ("configuration_id", "configuration")})
    delta = compare(before, after)
    facts = views["structure"]
    assert port_map(after, facts) == expected(design.top)
    assert views["index"] == load(directory / "slang/rtl_index.json")
    assert views["graph"] == load(directory / "slang/rtl_dependencies.json")
    refused = []
    for row in after["items"]:
        if row["family"] == "connection" and row["id"] not in facts:
            refused.append((at(ast, row["ast_path"])["port"]["name"], row["structure_refusal"]))
    assert not refused
    paths = []
    if design.top == "prim_count":
        paths = scope_paths(directory / "native.xml", design.top, facts, {
            "gen_cnts", "gen_cnts[0]", "gen_cnts[1]", "gen_cnts[0].gen_up_cnt", "gen_cnts[1].gen_dn_cnt"})
        assert sorted(f["selector"]["index"] for f in facts.values() if "selector" in f) == [0, 1]
    assert {x["id"] for x in delta["changes"]} == set(facts)
    return {"native_scopes": paths, "delta": delta, "facts": facts, "refused": refused, "ast_sha256": before["ast_sha256"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transfer", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    write_json(args.out, {case: check(args.transfer / case) for case in ("cva6", "opentitan")})
