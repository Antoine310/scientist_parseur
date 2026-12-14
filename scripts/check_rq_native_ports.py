"""Check port receipts against active hierarchy and independent CV32E40P facts."""
from collections import Counter
from pathlib import Path
import sys

from rtlprep.manifest import load_design
from rtlprep.native_bindings import bindings
from scripts.check_local_writers import load
from scripts.check_slice_writers import write_json
from scripts.oracle_cpu_port_bindings import CV32, CVA6


def verify(result, top, anchors):
    ports = {(r["instance"], r["port"]): r for r in result["items"]}
    assert len(ports) == len(result["items"])
    for child, port, line, expected, decl in anchors:
        row = ports[top+"."+child, port]
        assert row["source"][1] == line
        if decl is not None:
            assert row["signal"] == top+"."+expected and row["width"] == 1
    return ports


def check(manifests, reference, native, out):
    out.mkdir(parents=True)
    for stem, anchors in (("cv32e40p", CV32), ("cva6-rv64", CVA6)):
        design = load_design(manifests / (stem+".json"))
        hierarchy = load(manifests / (stem+"-native") / "rtl_hierarchy.json")
        result = bindings(design, hierarchy, load(native / (stem+".json")))
        rows = verify(result, design.top, anchors)
        if stem == "cv32e40p":
            assert len(rows) == 782 and result["totals"]["bound"] == 760
            expected = load(reference / "comparison.json")["checked_binding_widths"]
            structure = load(reference / "slang/rtl_structure.json")
            assert len(expected) == 725 and sum(expected.values()) == 4816
            for key, width in expected.items():
                fact = structure[key]
                row = rows[fact["instance"], fact["port"]]
                assert row["direction"] == fact["direction"] and row["width"] == width
                assert [(b["signal"], b["bit"]) for b in fact["actual_lsb_first"]] == [
                    (row["signal"], bit) for bit in range(width)]
        else:
            assert len(rows) == 4108 and result["totals"]["no_expression"] == 88
            assert Counter(r["direction"] for r in rows.values() if "signal" in r) == {"In": 2201, "Out": 964}
        write_json(out / (stem+".json"), result)
        print(stem, result["totals"])


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
