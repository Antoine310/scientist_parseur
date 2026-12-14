"""Check port deltas by independent traversal of declared layouts."""
from pathlib import Path
import sys

from rtlprep.manifest import load_design
from rtlprep.native_slices import slices
from scripts.check_local_writers import load
from scripts.check_slice_writers import write_json


def verify(result, previous):
    remaining = {(x["instance"], x["slot"]): x for x in previous["items"] if "refusal" in x}
    for x in result["items"]:
        old = remaining.pop((x["instance"], x["slot"]))
        assert old["refusal"] == x["previous"]
        if "refusal" in x:
            assert "signal" not in x
            continue
        assert x["signal"].startswith(old["parent"]+".")
        width, offset = x["root_width"], 0
        packed = False
        for s in x["steps"]:
            kind = s["kind"]
            if kind == "array":
                assert not packed and (s["index"]-s["left"])*(s["index"]-s["right"]) <= 0
                continue
            packed = True
            assert width == s["source"] and 0 < s["target"] <= width
            if kind == "field":
                names, sizes = zip(*s["layout"])
                i = names.index(s["field"])
                assert len(set(names)) == len(names) and sum(sizes) == width and sizes[i] == s["target"]
                start = sum(sizes[i+1:])
            else:
                left, right, a, b = s["left"], s["right"], s["a"], s["b"]
                domain = range(right, left+1) if left >= right else range(right, left-1, -1)
                stride, rem = divmod(width, len(domain))
                assert not rem and stride > 0
                if kind == "Element":
                    indices = [a]
                elif kind == "Simple":
                    indices = range(b, a+domain.step, domain.step)
                else:
                    assert kind in ("IndexedUp", "IndexedDown")
                    indices = range(a, a+b) if kind == "IndexedUp" else range(a-b+1, a+1)
                    if domain.step < 0:
                        indices = indices[::-1]
                assert len(indices)*stride == s["target"]
                start = domain.index(indices[0])*stride
                assert all(domain.index(v)*stride == start+j*stride for j, v in enumerate(indices))
            assert start == s["offset"]
            offset += start
            width = s["target"]
        assert (offset, width) == (x["offset"], x["width"])
    assert not remaining


def check(manifests, native, ports, out):
    out.mkdir(parents=True)
    for stem in ("cv32e40p", "cva6-rv64"):
        name = stem+".json"
        previous = load(ports / name)
        result = slices(load_design(manifests / name), load(manifests / (stem+"-native/rtl_hierarchy.json")),
                        load(native / name), previous)
        verify(result, previous)
        assert result["totals"]["mapped"] == (499 if stem == "cva6-rv64" else 5)
        print(stem, result["totals"])
        write_json(out / name, result)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
