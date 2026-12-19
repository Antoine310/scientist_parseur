"""Report every transition from frozen H19 to the extended compiler."""
from pathlib import Path
import json
import sys

from rtlprep.extended_priority import Extended
from rtlprep.native_ledger import keyed, require
from scripts.h20_inventory import audit

BASE = {"cva6-rv64": "01ccb9fc6c480f34c4154e75013fdcaa9a0b0de9e0e24b05f3dda1de90debfde",
        "cv32e40p": "a3d1d8b0dcccfffaf521c85f910a732af944b7463dbd5fe6dad51234579d281c"}


def delta(before, after):
    old, new = keyed(before["items"]), keyed(after["items"])
    require(new.keys() == old.keys(), "changed denominator")
    added = []
    for key, row in old.items():
        now = new[key]
        require(row["inventory"] == now["inventory"], "inventory drift")
        if row["status"] != "refused":
            require(now == row, "changed earlier outcome")
        elif now["status"] == "compiled":
            added.append(list(key))
    return sorted(added)


def compare(reports, root, stem):
    old = audit(reports, root, stem)
    require(old["summary"]["results_sha256"] == BASE[stem], "baseline drift")
    new = audit(reports, root, stem, Extended)
    new["added"] = delta(old, new)
    return new


if __name__ == "__main__":
    reports, root, stem, target = sys.argv[1:]
    result = compare(Path(reports), Path(root).resolve(), stem)
    with Path(target).open("x") as f:
        json.dump(result, f, sort_keys=True)
    print(result["summary"])
