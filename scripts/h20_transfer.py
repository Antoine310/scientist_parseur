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


PIN = "1f53696935df95886becefd65e7591f3d8f0381f95d37c49c7abd500a5007965"


def audit(reports, root):
    from rtlprep.process_coverage import measure
    from rtlprep.extended_priority import Extended

    design, ref, delivery, owners, rows = population(reports, root)
    require(seal(rows) == PIN, "transfer drift")
    return measure(design, root, ref, delivery, owners, rows, compiler=Extended)


if __name__ == "__main__":
    import json
    reports, root, target = sys.argv[1:]
    result = audit(Path(reports), Path(root).resolve())
    with Path(target).open("x") as f:
        json.dump(result, f, sort_keys=True)
    print(result["summary"])
