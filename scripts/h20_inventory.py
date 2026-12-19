"""Measure the unchanged H19 compiler on both pre-registered scopes."""
import json
from pathlib import Path
import sys

from rtlprep.local_priority import _Block
from rtlprep.native_ledger import require
from rtlprep.process_coverage import measure
from scripts.h19_oracle import panel
from scripts.h20_reference import PINS, reference, seal


def audit(reports, root, stem, compiler=_Block):
    design, ref, delivery, owners = panel(reports, root, stem)
    inventory = reference(design, root, ref, owners)
    require(seal(inventory) == PINS[stem], "inventory drift")
    return measure(design, root, ref, delivery, owners, inventory, compiler=compiler)


if __name__ == "__main__":
    reports, root, stem, target = sys.argv[1:]
    result = audit(Path(reports), Path(root).resolve(), stem)
    with Path(target).open("x") as f:
        json.dump(result, f, sort_keys=True)
    print(json.dumps(result["summary"], sort_keys=True))
