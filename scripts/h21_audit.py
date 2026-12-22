"""Reconcile the frozen H21 reference, historical partitions and physical source receipts."""
import json
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_conservation import audit
from rtlprep.native_balance import balance
from rtlprep.native_baseline import baseline
from rtlprep.native_census import census
from rtlprep.native_fidelity import reconcile, SCOPES
from rtlprep.native_ledger import ledger, require
from rtlprep.operator_lookup import encode
from scripts.h19_oracle import panel
from scripts.h21_reference import reference, REFERENCE

REPORTS = (
    "census delivery processes baseline balance adapters crossings anchors ledger ports "
    "positions slices domains packages residual types operators writes branches identifiers "
    "constructs macro fidelity bodies members nba-decisions written"
).split()
PINS = {
    "cv32e40p": "047441a3c0c1a1666eb9407f0c06753b8570d82df1e073735e3f04fe1d3003bb",
    "cva6-rv64": "0ec87e81ce8d12b6a6f50979869d9ce08f186289b0e3ff864d5b9b3cf589c64e",
}


def load(reports: Path, stem: str) -> dict:
    views = {}
    for name in REPORTS:
        folder = "rq-" + (name if name == "nba-decisions" else "native-" + name)
        row = json.loads((reports / folder / (stem+".json")).read_bytes())
        if name == "census":
            del row["source_fingerprint"]  # includes the absolute checkout path
        views[name] = row
    require(digest({n: digest(v) for n, v in views.items()}) == PINS[stem], "changed archive contents")
    return views


def verify(root: Path, views: dict) -> None:
    def selected(names):
        return {name: views[name] for name in names.split()}

    ref = views["census"]
    require(ledger(ref, **selected("ports positions slices domains packages residual types")) ==
            views["ledger"], "ledger changed")
    require(reconcile(root, ref, views["ledger"], views["anchors"], **{n: views[n] for n in SCOPES})
            == views["fidelity"], "fidelity changed")
    require(baseline(ref, **selected("ledger fidelity identifiers constructs processes macro"))
            == views["baseline"], "baseline changed")
    require(balance(ref, **selected("baseline delivery adapters crossings")) == views["balance"],
            "balance changed")


def run(reports: Path, root: Path, stem: str) -> dict:
    views = load(reports, stem)
    oracle = reference(reports, root, stem)
    require(digest(oracle) == REFERENCE[stem], "reference drift")
    design, ref, _, _ = panel(reports, root, stem)
    require(census(design, root) == ref, "per-instance replay")
    verify(root, views)
    return audit(root, views, oracle)


if __name__ == "__main__":
    reports, root, stem, target = sys.argv[1:]
    result = run(Path(reports), Path(root).resolve(), stem)
    with Path(target).open("xb") as f:
        f.write(encode(result))
    print(stem, digest(result))
