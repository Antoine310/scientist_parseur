"""Independent MSB-first packing and type closure checks."""
from pathlib import Path
import sys

from rtlprep.manifest import load_design
from rtlprep.native_type_paths import layouts
from scripts.check_local_writers import load
from scripts.check_rq_native_packages import verify_tokens
from scripts.check_slice_writers import write_json


def verify(result, previous):
    records = result["types"]
    roots = {k for k, v in previous["declarations"].items() if v["kind"] == "TypeAlias"}
    edges = []

    def walk(t, owner):
        width = t["width"]
        assert width > 0
        if t["kind"] == "TypeAlias":
            target = t["target"]
            edges.append((owner, target))
            if "layout" in records[target]:
                assert records[target]["layout"]["width"] == width
        elif t["kind"] == "PackedArrayType":
            assert (abs(t["left"]-t["right"])+1)*walk(t["element"], owner) == width
        elif t["kind"] == "EnumType":
            assert walk(t["base"], owner) == width
        elif t["kind"] in ("PackedStructType", "PackedUnionType"):
            fields = t["fields"]
            assert fields and len(fields) == len({f["name"] for f in fields})
            cursor = width
            for field in fields:
                size = walk(field["layout"], owner)
                if t["kind"] == "PackedStructType":
                    cursor -= size
                    assert field["offset"] == cursor
                else:
                    assert size == width and field["offset"] == 0
            assert t["kind"] == "PackedUnionType" or cursor == 0
        return width

    for name, row in records.items():
        if name in roots:
            assert row["source"] == previous["declarations"][name]["source"]
        if "refusal" not in row:
            walk(row["layout"], name)
    reached = roots.copy()
    while True:
        extra = {b for a, b in edges if a in reached} - reached
        if not extra:
            break
        reached |= extra
    assert reached == records.keys()
    return len(records), len(edges), len(set(edges))


def field_tokens(records):
    stack = list(records.values())
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            if "offset" in node:
                yield node
            stack.extend(node.values())
        elif isinstance(node, list):
            stack.extend(node)


def check(manifests, cv32, cv64, native, packages, out):
    out.mkdir(parents=True)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        reference, previous = load(native / name), load(packages / name)
        result = layouts(load_design(manifests / name), root, reference, previous)
        verify_tokens({"declarations": result["types"]}, reference, root)
        counts = verify(result, previous)
        assert all("layout" in v for v in result["types"].values())
        fields = list(field_tokens(result["types"]))
        tokens = {f"{i}::{f['name']}": f for i, f in enumerate(fields)}
        verify_tokens({"declarations": tokens}, reference, root)
        assert (*counts, len(fields)) == ((72, 39, 36, 441) if stem == "cva6-rv64" else (12, 2, 2, 21))
        print(stem, counts, len(fields))
        write_json(out / name, result)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
