"""Cross-check every #401 key and rerun the frozen H20 compiler on both scopes."""
from collections import Counter
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_ledger import keyed, require
from rtlprep.operator_lookup import encode
from rtlprep.snapshot_conservation import inspect, link
from scripts.h19_check import SELECT
from scripts.h19_oracle import panel
from scripts.h20_check import EXTRA
from scripts.h20_extended import compare
from scripts.h20_oracles import TABLES
from scripts.h20_real import CASES
from scripts.h20_transfer import audit as transfer
from scripts.h21_audit import load

UNQUALIFIED = {("rtl/cv32e40p_alu.sv", 338), ("rtl/cv32e40p_if_stage.sv", 212)}


def witnesses(records: list, stem: str, files: list) -> None:
    """Retrospective checks of the exact positive set. Never select input rows from it."""
    cv = stem == "cv32e40p"
    original = {SELECT["mux"]} if cv else {SELECT["ptr"], SELECT["fwd"]}
    checks = {k: "H20" for k in TABLES} if cv else {
        (file, case[0]): "H20_retrospective" for file, case in CASES.items()}
    if cv:
        checks.update(dict.fromkeys(EXTRA, "H20_retrospective"))
        checks.update(dict.fromkeys(UNQUALIFIED, "unqualified"))
    for rec in records:
        if rec["compiler"] != "compiled":
            continue
        key = rec["instance"], rec["slot"]
        if key in original:
            rec["witness"] = "H19"
            original.remove(key)
        else:
            idx, line, _ = rec["at"]
            site = files[idx], line
            require(site in checks, "unrecorded compilation")
            rec["witness"] = checks.pop(site)
    require(not original and not checks, "missing compilation")


def run(reports: Path, root: Path, stem: str) -> dict:
    views = load(reports, stem)
    design, ref, delivery, development = panel(reports, root, stem)
    inspection = inspect(design, root, ref, views)
    scopes = [compare(reports, root, stem)]
    if stem == "cva6-rv64":
        other = transfer(reports, root)
        require(other["summary"]["results_sha256"] ==
                "047c1a7debb91e4eeffd0675fa520c93a8d83214d7c7b2c1562347dc5b828282", "transfer changed")
        scopes.append(other)
    rules = keyed(row for doc in scopes for row in doc["items"])
    records = link(inspection, rules, ref)
    witnesses(records, stem, ref["files"])
    for row in records:
        row["scope"] = "development" if row["instance"] in development else "transfer"
    return dict(schema="snapshot_conservation_v1", configuration_id=ref["configuration_id"],
                population_sha256=ref["population_sha256"], delivery_sha256=digest(delivery),
                delivery=dict(Counter(r["status"] for r in delivery["items"])),
                compiler_sha256=[doc["summary"]["results_sha256"] for doc in scopes],
                files=ref["files"], processes=records)


if __name__ == "__main__":
    reports, root, stem, target = sys.argv[1:]
    result = run(Path(reports), Path(root).resolve(), stem)
    with Path(target).open("xb") as f:
        f.write(encode(result))
    print(stem, digest(result))
