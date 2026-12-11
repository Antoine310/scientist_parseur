"""Audit the archived CVA6 decoder holdout and project its local observations."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
from xml.etree import ElementTree
from zipfile import ZipFile

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import require, validate
from scripts.build_evidence_catalog_pr245 import RUN, REVISION, REPOSITORY, item
from scripts.run_cva6_compressed_decoder import UPSTREAM_COMMIT, verify_pinned_sources
from scripts.run_cva6_compressed_oracle import MUTATIONS, _oracle_failure_evidence

ARTIFACT = 16156594245
ARCHIVE_SHA256 = "92472259d3890c7b2304d299f7792ac65435cec5685d8975647e56e51bce8df6"
REPORT = "cva6_compressed_simulation.result.json"
GOLD = "pr44-gold/" + REPORT
SCOPE = "C.ADDI/C.NOP, C.ADDI4SPN, C.LW and C.SW on CVA6 cv32a6_imac_sv32."
COMPONENT = "compressed_decoder"


def build(archive_path, source_root):
    sources, _ = verify_pinned_sources(source_root)
    source_sha = file_sha(sources[-1])
    require(file_sha(archive_path) == ARCHIVE_SHA256, "CVA6 decoder archive SHA256")
    with ZipFile(archive_path) as archive:
        require(len(archive.namelist()) == len(set(archive.namelist())) and archive.testzip() is None,
                "CVA6 decoder ZIP integrity")
        raw = archive.read(GOLD)
        gold = json.loads(raw)
        xml = ElementTree.fromstring(archive.read("pr44-gold/simulation_results.xml"))
        testcases = xml.findall(".//testcase")
        require({t.get("name") for t in testcases} == {f"test_{f}" for f in MUTATIONS}
                and len(testcases) == 4 and all(len(t) == 0 for t in testcases), "gold xUnit cases")
        require(gold["variant"] == "gold" and gold["status"] == "passed"
                and gold["upstream_commit"] == UPSTREAM_COMMIT and gold["gold_source_sha256"] == source_sha
                and gold["completed_stimulus_vectors"] == 9216, "gold result and pin")
        for family in MUTATIONS:
            directory = f"pr44-{family}"
            receipt = json.loads(archive.read(f"{directory}/{REPORT}"))
            xml = archive.read(f"{directory}/simulation_results.xml")
            require(receipt["variant"] == family and receipt["gold_source_sha256"] == source_sha
                    and receipt["status"] == "expected_mutation_failure"
                    and receipt["completed_stimulus_vectors"] is None
                    and _oracle_failure_evidence(BytesIO(xml), family),
                    f"counterexample for {family} mutant")
    provenance = {
        "repository": REPOSITORY, "revision": REVISION, "run_id": RUN, "artifact_id": ARTIFACT,
        "archive_sha256": ARCHIVE_SHA256, "report": GOLD, "report_sha256": sha256(raw).hexdigest(),
    }
    rows = [
        item(
            "cva6.decoder.compressed-oracle", COMPONENT, "simulation_observation", "observed",
            "The four compressed families passed their independent ISA-based output and flag comparisons.",
            SCOPE, ["Two-state Verilator simulation, exhaustive low-halfword sweep for the four "
                    "families with zero upper halfword, plus deterministic upper-halfword samples."],
            ["Only flags are checked for reserved C.ADDI4SPN encodings.",
             "No formal proof, architectural retirement, or full CVA6 validation follows."],
            {"family_tests": len(testcases), "vectors": gold["completed_stimulus_vectors"]},
            provenance, "/completed_stimulus_vectors", cva6=True,
        ),
    ]
    catalog = {"schema_version": 1, "items": rows}
    validate(catalog)
    return catalog


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "source-root", "out"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    args.out.write_text(json.dumps(build(args.archive, args.source_root), indent=2) + "\n")


if __name__ == "__main__":
    main()
