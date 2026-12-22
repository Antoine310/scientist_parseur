"""Reconcile local solver and simulator observations, never execute a design."""
from collections import Counter
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.lot7_reserve import parse_json, read_file, verify_results, plan, verified


def compare(folder: Path, tables: dict, p: dict) -> dict:
    by_tool = {tool: {} for tool in p["simulators"]}
    versions, proofs, warnings = set(), {}, Counter()
    require({x.name for x in folder.iterdir()} == tables.keys(), "incomplete run")
    for key, t in tables.items():
        raw = parse_json(read_file(folder/key))
        versions.add(tuple(raw["versions"]))
        runs = raw["samples"]
        require(len(runs) == len(t["traces"]), "variant population")
        if raw["proofs"]:
            proofs[key] = raw["proofs"]
        for col in by_tool:
            by_tool[col][key] = [r[col] for r in runs]
        for r in runs:
            warnings.update(r["warnings"])
    require(len(versions) == 1, "mixed toolchains")
    result = {k+".json": encode(v) for k, v in by_tool.items()}
    result["checks.json"] = encode(dict(versions=versions.pop(), proofs=proofs, warnings=warnings))
    verify_results(result, tables, p)
    return result


if __name__ == "__main__":
    package, folder = map(Path, sys.argv[1:])
    data = verified(package)
    tables = parse_json(data["expected.json"])
    for name, raw in compare(folder, tables, plan()).items():
        require(raw == data[name], "private replay drift")
    print("Private replay matched.")
