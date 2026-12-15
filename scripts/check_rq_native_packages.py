"""Recompute the reachable set without the producer work queue."""
from collections import Counter
import json
import re
from pathlib import Path
import sys

from rtlprep.manifest import load_design
from rtlprep.native_packages import packages
from scripts.check_local_writers import load


def verify(result, reference):
    declarations = result["declarations"]
    uses, edges = result["uses"], result["edges"]
    assert all(r["instance"] in reference["instances"] for r in uses)
    for group, key in ((uses, "instance"), (edges, "owner")):
        assert len({(r[key], r["ordinal"], r["role"]) for r in group}) == len(group)
    reached = {r["target"] for r in uses}
    direct = len(reached)
    while True:
        targets = {r["target"] for r in edges if r["owner"] in reached}
        if targets <= reached:
            break
        reached |= targets
    assert reached == declarations.keys() and all(r["owner"] in reached for r in edges)
    return direct, len(reached)-direct


def verify_tokens(result, reference, root):
    files = {}
    for symbol, row in result["declarations"].items():
        file, line, column = row["source"]
        if file not in files:
            files[file] = (root / reference["files"][file]).read_bytes().splitlines()
        text = files[file][line-1][column-1:]
        name = symbol.split("::")[-1].split(".")[-1]
        assert re.match(rb"[a-zA-Z_][a-zA-Z_0-9$]*", text).group().decode() == name


def check(manifests, cv32, cv64, native, out):
    out.mkdir(parents=True)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        reference = load(native / name)
        result = packages(load_design(manifests / name), root, reference)
        counts = Counter(result["declarations"][r["target"]]["kind"] for r in result["uses"])
        verify_tokens(result, reference, root)
        sizes = verify(result, reference)
        assert sizes == ((898, 95) if stem == "cva6-rv64" else (493, 0))
        print(stem, counts, sizes, len(result["edges"]))
        assert counts == (dict(TypeAlias=9531, EnumValue=2127, Parameter=599, Subroutine=459)
                          if stem == "cva6-rv64" else dict(TypeAlias=910, EnumValue=1135, Parameter=628))
        data = json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
        assert len(data) <= 16*1024*1024
        (out / name).write_bytes(data)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
