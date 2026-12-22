"""Verify the frozen public receipts, optionally checking both private directories."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from rtlprep.native_ledger import require
from scripts.h_plan import ROOT, summary
from scripts.h_verify import records, verify_both
from scripts.verify_rq3_reserve import parse_json

PIN = "2771a2d4be088e75cefc51e139b082044c474a8c5ea8cafd4baa91c1d7c743a9"


def public():
    plan = summary((ROOT/"plan.json").read_bytes())
    receipt = parse_json((ROOT/"receipt.json").read_bytes())
    expected = dict(plan["strata"]["H"], schema="o8h_v1", sha256=PIN)
    require(json.dumps(receipt, sort_keys=True) == json.dumps(expected, sort_keys=True),
            "public receipt")
    return receipt


def audit(old, new):
    verify_both(old, new, public())
    public_files = {sha256(p.read_bytes()).digest() for base in ("benchmarks", "examples")
                    for p in (ROOT.parents[1]/base).rglob("*.sv") if p.is_file()}
    for root in (old, new):
        require(all(sha256(src).digest() not in public_files for src, _, _ in records(root)),
                "public reuse")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", nargs=2, type=Path)
    parser.add_argument("ci", nargs="*")
    args = parser.parse_args()
    if args.private:
        try:
            audit(*args.private)
        except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
            parser.exit(1, "Private verification rejected.\n")
        print("Private verification passed.")
    else:
        print(json.dumps(public(), sort_keys=True))
