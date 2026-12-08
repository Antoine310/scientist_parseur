"""Audit and project the pinned encoder and UART CI evidence."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import require, validate
from scripts.audit_rtlprep_archives import named, source_bytes
from scripts.build_evidence_catalog_pr245 import REPOSITORY
from scripts.rtl_fixtures import verify_checkout
from scripts import run_priority_encoder_pr252 as encoder
from scripts import run_rxuart_pr253 as uart


def build(path, roots, receipt):
    require(__debug__, "active assertions required by the scientific oracles")
    require(file_sha(path) == receipt["archive_sha256"], "archive SHA-256")
    results = []
    with ZipFile(path) as archive:
        require(len(set(archive.namelist())) == len(archive.namelist()) and archive.testzip() is None,
                "archive CRC or member ambiguity")
        for design, contract, name, prefix in (
            ("verilog-axis", encoder, "priority_encoder", "pr252-encoder"),
            ("wbuart32", uart, "rxuart", "pr253-uart"),
        ):
            root = roots / design
            verify_checkout(root, contract.ENTRY)
            fixture = source_bytes(receipt["revision"], f"tests/fixtures/{contract.FIXTURE.name}")
            hashes = {Path(contract.RTL).name: file_sha(root / contract.RTL),
                      contract.FIXTURE.name: sha256(fixture).hexdigest()}
            member = named(archive, f"{prefix}/", "/summary.json")
            directory = member.rsplit("/", 1)[0]
            data = contract.interpret(lambda filename: archive.read(f"{directory}/{filename}"), hashes)
            source = dict(receipt, repository=REPOSITORY, report=member,
                          report_sha256=sha256(archive.read(member)).hexdigest())
            subject = {"design": design, "component": name, "repository": contract.ENTRY["repository"],
                       "revision": contract.ENTRY["commit"]}
            if contract is encoder:
                results.extend([
                    row("priority-encoder.extremal-selection", subject, "formal_proof",
                        "The selected active index is extremal, with matching one-hot payload and correct validity.",
                        "Width 2, 3, 5 or 8, both LSB-first and MSB-first.",
                        ["Binary combinational inputs."], ["Payload on a zero input is outside the contract."],
                        {"configurations": len(data["simulation"])}, source, "/formal/prove"),
                    row("priority-encoder.input-sweep", subject, "simulation_observation",
                        "All enumerated vectors agreed with the independent min/max and valid oracle.",
                        "Complete enumeration for the eight configured instances.",
                        ["Settled simulation of binary inputs."], ["Payload on a zero input is outside the contract."],
                        {"vectors": sum(p["vectors"] for p in data["simulation"].values())},
                        source, "/simulation"),
                ])
            else:
                profiles = data["profiles"]
                results.extend([
                    row("rxuart.directed-8n1", subject, "simulation_observation",
                        "Valid frames decoded the expected octets, including after the error and break windows.",
                        "Directed pinned rxuart 8N1 with 16 and 31 cycles per bit.",
                        ["Initial reset and high idle window."], ["Two profiles of 8N1 frames only."],
                        {"samples": sum(p["cycles"] for p in profiles.values()), "profiles": len(profiles)},
                        source, "/profiles"),
                    row("rxuart.error-recovery-strobes", subject, "simulation_observation",
                        "A delayed output strobe was observed after the bad stop and after release of a held-low break.",
                        "The two directed bad-stop and break trajectories in the pinned 8N1 bench.",
                        ["Initial reset and exactly the archived wire schedules."],
                        ["An observation at the ports. Internal causation and other formats remain open."],
                        {"profiles_with_both_strobes": sum(
                            bool(p["windows"]["invalid_stop"]["writes"] and p["windows"]["released"]["writes"])
                            for p in profiles.values()
                        )}, source, "/profiles"),
                ])
    catalog = {"schema_version": 1, "items": results}
    validate(catalog)
    return catalog


def row(id, subject, kind, claim, scope, assumptions, limits, metrics, source, pointer):
    return {
        "id": id, "subject": subject, "kind": kind, "verdict": "proved" if kind == "formal_proof" else "observed",
        "claim": claim, "scope": scope, "assumptions": assumptions, "limits": limits, "metrics": metrics,
        "provenance": dict(source, pointer=pointer),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "sources-root", "out"):
        parser.add_argument("--" + name, required=True, type=Path)
    for name in ("run-id", "artifact-id"):
        parser.add_argument("--" + name, required=True, type=int)
    for name in ("revision", "archive-sha256"):
        parser.add_argument("--" + name, required=True)
    a = parser.parse_args()
    receipt = {key: getattr(a, key) for key in ("run_id", "artifact_id", "revision", "archive_sha256")}
    result = build(a.archive, a.sources_root, receipt)
    a.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
