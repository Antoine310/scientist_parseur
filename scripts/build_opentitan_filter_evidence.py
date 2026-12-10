"""Build the scoped OpenTitan filter catalog from its two exact CI ZIPs."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import require, validate
from rtlprep.evidence_verify import strict_object, verify_catalog
from scripts.check_opentitan_filter_archives import check_formal, check_simulation, read_report
from scripts.oracle_opentitan_filter import REVISION, WINDOWS
from scripts.run_opentitan_filter import verify_checkout

ROOT = Path(__file__).resolve().parents[1]
PINS_FILE = ROOT / "evidence/opentitan-filter-pr290-sources.json"
CATALOG = ROOT / "evidence/opentitan-filter-pr290.json"
LIMIT = "Limited to this pinned binary synchronous profile. The asynchronous synchronizer and CDC are outside the contract."
FORMAL_ASSUMPTIONS = ["Reset asserted at the initial clock sample. Sample and bypass are symbolic at each step."]


def item(window, label, kind, verdict, claim, assumptions, limits, metrics, provenance, pointer):
    return {
        "id": f"opentitan.prim_filter.cycles{window}.{label}",
        "subject": {"design": "OpenTitan", "component": "prim_filter",
                    "repository": "lowRISC/opentitan", "revision": REVISION},
        "kind": kind, "verdict": verdict, "claim": claim,
        "scope": f"AsyncOn=0, Cycles={window}, pinned upstream RTL.",
        "assumptions": assumptions, "limits": [LIMIT, *limits], "metrics": metrics,
        "provenance": {**provenance, "pointer": pointer},
    }


def build(sim, formal, source_root):
    verify_checkout(source_root)
    pins = json.loads(PINS_FILE.read_bytes(), object_pairs_hook=strict_object)
    items = []
    for mode, path in (("simulation", sim), ("formal", formal)):
        source = pins[mode]
        require(path.is_file() and path.stat().st_size <= 1024 * 1024
                and file_sha(path) == source["archive_sha256"], f"filter {mode} archive SHA-256")
        proof = mode == "formal"
        with ZipFile(path) as archive:
            report, member, digest = read_report(archive, source["revision"], formal=proof)
            provenance = {"repository": "Antoine310/scientist_parseur", **source,
                          "report": member, "report_sha256": digest}
            if proof:
                check_formal(archive, report)
                for n in WINDOWS:
                    items.append(item(n, "equivalence", "formal_proof", "proved",
                                      "Induction proves sampled port equivalence with a saturating run-length reference.",
                                      FORMAL_ASSUMPTIONS, ["The claim is local to the primitive and harness."],
                                      {}, provenance, f"/results/prove-cycles-{n}"))
                    items.append(item(n, "bypass-witness", "formal_cover", "witnessed",
                                      "A trace reaches reactivation with a held high output and current low input after training in bypass.",
                                      FORMAL_ASSUMPTIONS, ["This is an existential claim for this harness."],
                                      {"witnesses": 1}, provenance, f"/results/cover-cycles-{n}"))
            else:
                for n, metrics in check_simulation(archive, report).items():
                    items.append(item(n, "ports", "simulation_observation", "observed",
                                      "The sampled port agrees with an independent history of input values before and after each driven edge.",
                                      ["Verilator 5.040 and the archived binary stimulus, including resets and bypass."],
                                      ["The observations are limited to the issued vectors."], metrics, provenance,
                                      f"/profiles/cycles-{n}"))
    catalog = {"schema_version": 1, "items": items}
    validate(catalog)
    return catalog, {pins["simulation"]["artifact_id"]: sim, pins["formal"]["artifact_id"]: formal}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("simulation", "formal", "source-root"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.source_root.resolve()), "output within official checkout")
    catalog, archives = build(args.simulation, args.formal, args.source_root.resolve())
    with args.out.open("x") as stream:
        json.dump(catalog, stream, indent=2)
        stream.write("\n")
    receipt = verify_catalog(args.out, archives)
    print(json.dumps({key: receipt[key] for key in ("catalog_sha256", "verified_items")}, indent=2))


if __name__ == "__main__":
    main()
