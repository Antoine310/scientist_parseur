"""Independently enumerate declared indices and check exact ordinal partitions."""
import json
from pathlib import Path
import sys

from rtlprep.manifest import load_design
from rtlprep.native_positions import positions
from scripts.check_local_writers import load


def verify(result, ref):
    for path, block in ref["instances"].items():
        rows = result["items"].get(path, [])
        assert [x["slot"] for x in rows] == [i for i, (f, _, _) in enumerate(block["sites"])
                                             if f in ("conversion", "element_select", "range_select")]
        for x in rows:
            if "refusal" in x:
                continue
            m, n = x["source"], x["target"]
            if "mode" in x:
                if n > m:
                    assert x["signed_in"] == x["signed_out"]
                    assert x["mode"] == ("sign_extend" if x["signed_in"] else "zero_extend")
                else:
                    assert x["mode"] == ("same_width" if m == n else "truncate_msb")
                continue
            lft, rgt, a, b = x["left"], x["right"], x["a"], x["b"]
            assert 0 < m <= 1_000_000 and 0 < n <= m
            domain = range(rgt, lft + 1) if rgt <= lft else range(rgt, lft - 1, -1)
            step, rem = divmod(m, len(domain))
            assert not rem
            if x["kind"] == "Simple":
                seq = range(b, a + 1) if b <= a else range(b, a - 1, -1)
            elif x["kind"] == "Element":
                seq = [a]
            else:
                assert x["kind"] in ("IndexedDown", "IndexedUp")
                seq = range(a, a+b) if x["kind"] == "IndexedUp" else range(a-b+1, a+1)
                if domain.step < 0:
                    seq = reversed(seq)
            assert all(domain.index(i)*step == x["offset"] + j*step for j, i in enumerate(seq))
            assert n == step * (1 if b is None else abs(a-b)+1 if x["kind"] == "Simple" else b)


def check(manifests, cv32, cv64, native, out):
    out.mkdir(parents=True)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        ref = load(native / (stem+".json"))
        result = positions(load_design(manifests / (stem+".json")), root, ref)
        verify(result, ref)
        expected = (5270, 1707, 820) if stem == "cv32e40p" else (72217, 27885, 5320)
        assert tuple(result["totals"][k]["mapped"] for k in ("conversion", "element_select", "range_select")) == expected
        if stem == "cva6-rv64":
            assert result["totals"]["range_select"]["outside"] == 1
        data = json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
        assert len(data) <= 32*1024*1024
        (out / (stem+".json")).write_bytes(data)
        print(stem, result["totals"], len(data))


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
