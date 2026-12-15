"""Exhaustive window oracle for the two pinned elaborations."""
from pathlib import Path
import sys

from rtlprep.manifest import load_design
from rtlprep.native_index_domain import domains
from scripts.check_local_writers import load
from scripts.check_slice_writers import write_json


def verify(row):
    if row["status"] == "refused":
        assert row["reason"] == "outside" and row["kind"] == "Element"
        assert (row["value"]-row["left"])*(row["value"]-row["right"]) > 0
        return
    lft, rgt, size = row["left"], row["right"], row["size"]
    assert 0 < size <= abs(lft-rgt)+1 <= 1000000
    direction = 1 if lft >= rgt else -1
    indices = range(rgt, lft+direction, direction)
    expected = {}
    for j in range(len(indices)-size+1):
        a, b = indices[j], indices[j+size-1]
        key = max(a, b) if row["kind"] == "IndexedDown" else min(a, b)
        bits = row["bits"]
        raw = key % (2**bits)
        if row["signed"] and raw >> (bits-1):
            raw -= 2**bits
        if key == raw:
            expected[key] = j*row["stride"]
    if row["status"] == "literal":
        assert expected[row["value"]] == row["offset"]
    else:
        assert row["status"] == "conditional" and expected
        assert len(expected) == row["high"]-row["low"]+1
        assert expected == {v: row["offset_at_low"]+(v-row["low"])*row["scale"]
                            for v in range(row["low"], row["high"]+1)}


def check(manifests, cv32, cv64, native, positions, out):
    out.mkdir(parents=True)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        prior = load(positions / name)
        result = domains(load_design(manifests / name), root, load(native / name), prior)
        for row in result["items"]:
            verify(row)
        assert len(result["items"]) == (2949 if stem == "cva6-rv64" else 127)
        assert result["totals"] == ({"conditional": 2680, "literal": 204, "refused": 65}
                                    if stem == "cva6-rv64" else {"literal": 110, "conditional": 17})
        print(stem, result["totals"])
        write_json(out / name, result)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
