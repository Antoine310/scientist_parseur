"""Enumerate process keys without asking the priority compiler for candidates."""
from collections import Counter
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_census import census
from rtlprep.native_ledger import require
from scripts.h19_oracle import panel


def reference(design, root, ref, owners):
    expected = {(o, s) for o in owners for s, site in enumerate(ref["instances"][o]["sites"])
                if site[0] == "process"}
    rows = {}

    def visit(o, s, family, node, locate):
        if family != "process" or o not in owners:
            return
        stats = Counter()
        depth = 0

        def count(x):
            nonlocal depth
            stats[x.kind.name] += 1
            if x.kind.name == "ForLoop":
                def nested(y):
                    nonlocal depth
                    if y.kind.name == "ForLoop":
                        depth = 1
                x.body.visit(nested)

        node.body.visit(count)
        kind = node.procedureKind.name
        rows[o, s] = [kind, locate(node.location), stats["Assignment"], stats["Case"],
                      stats["ForLoop"], bool(depth)]
    require(census(design, root, observe_location=visit) == ref and rows.keys() == expected,
            "process inventory")
    return rows


def seal(rows):
    return digest([[*key, *rows[key]] for key in sorted(rows)])


if __name__ == "__main__":
    reports, root, stem = sys.argv[1:]
    root = Path(root).resolve()
    design, ref, _, owners = panel(Path(reports), root, stem)
    rows = reference(design, root, ref, owners)
    print(stem, seal(rows), Counter(r[0] for r in rows.values()))
    print([sum(bool(r[i]) for r in rows.values() if r[0] == "AlwaysComb") for i in [3, 4, 5]])


PINS = {
    "cva6-rv64": "82d1c63174ca479cbea82e3dd77c231eaefe7e0542ba3a68c87c9f905f435754",
    "cv32e40p": "e9c74e1a874074e0f97fb16647196ff33dae0661ecb87615f2e18c9ecf22b9e0",
}
