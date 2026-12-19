"""Transfer denominator disjoint from the three H19 development instances."""
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from scripts.h19_oracle import panel
from scripts.h20_reference import reference, seal


def population(reports, root):
    design, ref, delivery, development = panel(reports, root, "cva6-rv64")
    owners = set(ref["instances"])-development
    rows = reference(design, root, ref, owners)
    require(len(owners) == 401 and len(rows) == 1113, "transfer denominator")
    return design, ref, delivery, owners, rows


if __name__ == "__main__":
    reports, root = sys.argv[1:]
    rows = population(Path(reports), Path(root).resolve())[-1]
    comb = [r for r in rows.values() if r[0] == "AlwaysComb"]
    print(seal(rows), len(comb), sum(bool(r[1]) and r[3] == 1 for r in comb))
