"""Compare semantic descendants with the frozen lexical ancestor oracle, slot by slot."""
from collections import Counter
import json
from pathlib import Path
import sys

from rtlprep.native_control import trace
from rtlprep.native_ledger import keyed, require
from scripts.h19_oracle import oracle, panel, PINS, seal


def compare(report: dict, reference: dict) -> dict:
    processes = keyed(report["processes"])
    rows = keyed(report["items"])
    paths, roles = {}, Counter()
    for key, row in rows.items():
        if row["status"] == "continuous":
            require(row["process"] is None and not row["path"], "continuous control")
            paths[key] = ["continuous", None, []]
        elif row["status"] == "path":
            proc = processes[key[0], row["process"]]
            steps = [[p["at"], p["arm"]] for p in row["path"]]
            paths[key] = [proc["kind"], proc["at"], steps]
            roles.update("item" if role.startswith("item") else role for _, role in steps)
    require(paths.keys() == reference.keys(), "physical scope disagreement")
    for key, actual in paths.items():
        require(actual == reference[key], f"control path disagreement at {key}")
    return dict(totals=report["totals"], roles=dict(roles), path_sha256=seal(paths))


def audit(reports, root, stem):
    design, ref, delivery, owners = panel(reports, root, stem)
    expected = oracle(design, root, ref, delivery, owners)
    require(seal(expected) == PINS[stem], "oracle drift")
    report = trace(design, root, ref, delivery, owners)
    summary = compare(report, expected)
    require(summary["totals"]["refused"] == (91 if stem == "cva6-rv64" else 369),
            "historical refusals")
    return summary


if __name__ == "__main__":
    reports, root, stem = sys.argv[1:]
    print(json.dumps(audit(Path(reports), Path(root).resolve(), stem), sort_keys=True))
