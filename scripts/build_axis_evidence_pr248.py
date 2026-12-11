"""Build the AXI-Stream catalog from an independently checked PR247 archive."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import require, validate
from scripts.audit_rtlprep_archives import named, source_bytes
from scripts.rtl_fixtures import verify_checkout
from scripts.run_axis_register_formal_pr247 import ENTRY, PROPERTY, RTL, interpret, property_line


def build(archive_path, source_root, *, revision, run_id, artifact_id, archive_sha256):
    require(__debug__, "active assertions required by trace replay")
    verify_checkout(source_root, ENTRY)
    fixture = source_bytes(revision, f"tests/fixtures/{PROPERTY.name}")
    require(fixture == PROPERTY.read_bytes(), "property source differs from the CI revision")
    hashes = {Path(RTL).name: file_sha(source_root / RTL), PROPERTY.name: sha256(fixture).hexdigest()}
    require(file_sha(archive_path) == archive_sha256, "AXI-Stream archive SHA256")
    with ZipFile(archive_path) as archive:
        require(len(archive.namelist()) == len(set(archive.namelist())) and archive.testzip() is None,
                "AXI-Stream ZIP integrity")
        member = named(archive, "pr247-axis-formal/", "/summary.json")
        directory = member.rsplit("/", 1)[0]
        audited = interpret(lambda name: archive.read(f"{directory}/{name}"), hashes, property_line(PROPERTY))
        report_sha256 = sha256(archive.read(member)).hexdigest()

    subject = {"design": "verilog-axis", "component": "axis_register", "repository": ENTRY["repository"],
               "revision": ENTRY["commit"]}
    source = {"repository": "Antoine310/scientist_parseur", "revision": revision, "run_id": run_id,
              "artifact_id": artifact_id, "archive_sha256": archive_sha256,
              "report": member, "report_sha256": report_sha256}
    base = {
        "subject": subject,
        "scope": "REG_TYPE=2, 16-bit AXI-Stream data, keep/last/id/dest/user enabled.",
        "assumptions": audited["assumptions"],
        "limits": audited["limits"],
    }
    contents = {
        "schema_version": 1,
        "items": [
            dict(base, id="verilog-axis.axis-register.skid-queue-safety", kind="formal_proof", verdict="proved",
                 claim="ABC PDR proves ordered preservation of accepted beats, capacity two and output stability while stalled.",
                 metrics={}, provenance=dict(source, pointer="/tasks/prove")),
            dict(base, id="verilog-axis.axis-register.skid-queue-covers", kind="formal_cover", verdict="witnessed",
                 claim="The port traces exhibit distinct full beats under stall, drain after full, and simultaneous enqueue and dequeue.",
                 metrics={"witnesses": len(audited["tasks"]["cover"]["witnesses"])},
                 provenance=dict(source, pointer="/tasks/cover/witnesses")),
        ],
    }
    validate(contents)
    return contents


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "source-root", "out"):
        parser.add_argument("--" + name, required=True, type=Path)
    for name in ("run-id", "artifact-id"):
        parser.add_argument("--" + name, required=True, type=int)
    for name in ("revision", "archive-sha256"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    result = build(args.archive, args.source_root, revision=args.revision, run_id=args.run_id,
                   artifact_id=args.artifact_id, archive_sha256=args.archive_sha256)
    args.out.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
