"""Verify every compiler-opened include buffer against pinned CPU source trees."""
import argparse
from collections import Counter
from hashlib import sha1, sha256
import json
from pathlib import Path
import re

from rtlprep.manifest import load_design
from rtlprep.native_hierarchy import project
from scripts.check_cva6_core_filelist import trees
from scripts.cv32e40p_pr63 import COMMIT as CV32_REVISION
from scripts.oracle_cpu_include_provenance import CVA6_ANCHORS, IBEX_ANCHORS
from scripts.oracle_ibex_core_inventory import REVISION as IBEX_REVISION
from scripts.rtl_fixtures import git

INCLUDE = re.compile(r'^\s*`include\s+"([^"]+)"')


def standalone_tree(root, revision):
    if git(root, "rev-parse", "HEAD") != revision or git(root, "rev-parse", "--show-toplevel") != str(root):
        raise ValueError(f"Unexpected checkout for the include provenance oracle: {root}")
    entries = {}
    for entry in git(root, "ls-tree", "-r", "-z", revision).split("\0"):
        if entry:
            fields, name = entry.split("\t", 1)
            mode, kind, pin = fields.split()
            if mode in ("100644", "100755"):
                entries[name] = (kind, pin)
    return entries


def verify(rows, root, inventory, anchors):
    touched = {}
    used = Counter()

    def pinned(relative):
        if relative not in touched:
            file = root / relative
            entry = inventory.get(relative)
            if not entry or entry[0] != "blob" or file.resolve() != file:
                raise ValueError(f"Include provenance Git pin mismatch: {relative}")
            data = file.read_bytes()
            if sha1(f"blob {len(data)}\0".encode() + data).hexdigest() != entry[1]:
                raise ValueError(f"Include provenance Git pin mismatch: {relative}")
            touched[relative] = (data, entry[1])
        return touched[relative]

    receipts = {}
    for row in rows:
        path = Path(row["path"]).relative_to(root).as_posix()
        where = row["included_from"]
        parent = Path(where["file"]).relative_to(root).as_posix()
        data, pin = pinned(path)
        source, parent_pin = pinned(parent)
        lines = source.decode().splitlines()
        line = where["line"]
        directive = INCLUDE.match(lines[line - 1]) if 0 < line <= len(lines) else None
        if directive is None or not (path == directive[1] or path.endswith("/" + directive[1])):
            raise ValueError(f"Include directive does not name {path} at {parent}:{line}")
        digest = sha256(data).hexdigest()
        if row["sha256"] != digest:
            raise ValueError(f"Compiler buffer digest differs from the pinned bytes: {path}")
        key = (parent, line, path)
        used[key] += 1
        receipts[key] = {"included_from": parent, "line": line, "path": path, "sha256": digest,
                         "blob": pin, "including_blob": parent_pin}
    if not set(anchors) <= used.keys():
        raise ValueError("Missing source-anchored compiler include")
    return {"opens": sum(used.values()), "sites": len(used), "headers": len({key[2] for key in used}),
            "rows": [{**receipts[key], "opens": used[key]} for key in sorted(used)]}


def run(manifests, cv32, cva6, ibex, ibex_manifest):
    profiles = (
        ("cv32e40p", cv32, manifests / "cv32e40p.json", standalone_tree(cv32, CV32_REVISION), ()),
        ("cva6-rv64", cva6, manifests / "cva6-rv64.json", trees(cva6), CVA6_ANCHORS),
        ("ibex", ibex, ibex_manifest, standalone_tree(ibex, IBEX_REVISION), IBEX_ANCHORS),
    )
    result = {}
    for name, root, manifest, pins, anchors in profiles:
        first = project(load_design(manifest), include_buffers=True)
        result[name] = {**verify(first["include_buffers"], root, pins, anchors),
                        "source_fingerprint": first["source_fingerprint"]}
    return {"scope": "native_opened_include_buffers_with_git_provenance", "designs": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("manifests", "cv32", "cva6", "ibex", "ibex-manifest", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    roots = (args.cv32.resolve(), args.cva6.resolve(), args.ibex.resolve())
    if any(output.is_relative_to(root) for root in roots):
        raise ValueError("Keep the include receipt outside the official RTL checkouts")
    result = run(args.manifests.resolve(), *roots, args.ibex_manifest.resolve())
    with output.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
