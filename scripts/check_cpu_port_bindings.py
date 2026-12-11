"""Check the bounded native port-connection join on the #257 manifests."""
import argparse
import json
from pathlib import Path

from rtlprep.manifest import load_design
from rtlprep.native_hierarchy import project
from scripts.oracle_cpu_port_bindings import CV32_FILE, CV32, CVA6_FILE, CVA6, verify


def run(manifests, cv32, cva6):
    report = {}
    for stem, root, relative, anchors in (
        ("cv32e40p", cv32, CV32_FILE, CV32), ("cva6-rv64", cva6, CVA6_FILE, CVA6)
    ):
        design = load_design(manifests / f"{stem}.json")
        targets = tuple((f"{design.top}.{child}", port) for child, port, *_ in anchors)
        snapshot = project(design, input_bindings=targets)
        rows = snapshot["input_bindings"]
        counts = verify(rows, root, design.top, relative, anchors)
        report[stem] = {"counts": counts, "rows": rows, "source_fingerprint": snapshot["source_fingerprint"]}
    return {"scope": "scalar_parent_name_to_child_input_binding", "designs": report}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("manifests", "cv32", "cva6", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    result = run(args.manifests.resolve(), args.cv32.resolve(), args.cva6.resolve())
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
