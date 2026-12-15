"""Verify partition, formals and declared bit paths independently."""
from pathlib import Path
import sys

from rtlprep.manifest import load_design
from rtlprep.native_port_residual import residual
from scripts.check_local_writers import load
from scripts.check_rq_native_slices import verify as verify_paths
from scripts.check_slice_writers import write_json


def verify(result, hierarchy, ports, prior):
    pending = {(r["instance"], r["slot"]): r["refusal"] for r in prior["items"] if "refusal" in r}
    originals = {(r["instance"], r["slot"]): r for r in ports["items"]}
    widths = {(r["path"], p["name"]): p["packed_width"] for r in hierarchy["instances"] for p in r["ports"]}
    for row in result["items"]:
        key = row["instance"], row["slot"]
        assert row["previous"] == pending.pop(key)
        old = originals[key]
        status = row["status"]
        if status in ("equivalent_bits", "fill"):
            assert widths[key[0], old["port"]] == row["width"] > 0
        if status == "equivalent_bits":
            assert row["previous"] == "type_mismatch"
            verify_paths({"items": [dict(row, previous=old["refusal"])]}, {"items": [old]})
        elif status == "fill":
            assert old["direction"] == "In" and row["token"] == "'" + str(row["bit"]) and row["bit"] in (0, 1)
        elif status == "output_without_expression":
            assert old["direction"] == "Out" and old["refusal"] == "no_expression"
        else:
            assert status == "unresolved" and row["reason"]
    assert not pending


def check(manifests, native, ports, slices, out):
    out.mkdir(parents=True)
    for stem in ("cv32e40p", "cva6-rv64"):
        name = stem+".json"
        hierarchy = load(manifests / (stem+"-native/rtl_hierarchy.json"))
        previous, prior = load(ports / name), load(slices / name)
        result = residual(load_design(manifests / name), hierarchy, load(native / name), previous, prior)
        verify(result, hierarchy, previous, prior)
        expected = (dict(unresolved=110, equivalent_bits=191, output_without_expression=88, fill=55)
                    if stem == "cva6-rv64" else dict(unresolved=12, output_without_expression=5))
        assert result["totals"] == expected
        print(stem, result["totals"])
        write_json(out / name, result)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
