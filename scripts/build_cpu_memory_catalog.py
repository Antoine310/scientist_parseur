"""Build scoped MCP receipts for #204 word-memory effects on three pinned cores."""
from contextlib import ExitStack
from hashlib import sha256
import argparse
import json
import os
from pathlib import Path
from zipfile import ZipFile

from rtlprep.census_query import _stream_sha
from rtlprep.evidence_catalog import fields, hex_digest, require, validate
from rtlprep.evidence_verify import (
    MAX_ARCHIVE_BYTES, MAX_EXPANDED_BYTES, MAX_MEMBERS, archive_args, strict_object, verify_catalog,
)
from scripts.audit_rtlprep_archives import audit_cpu, named, source_bytes
from scripts.check_cva6_core_elaboration import CONFIG64
from scripts.check_cva6_core_filelist import PINS
from scripts.cv32e40p_pr63 import COMMIT as CV32_REVISION
from scripts.oracle_core_memory_pr204 import PROGRAMS, interpret
from scripts.oracle_cva6_axi_memory import READ_DELAYS, verify as verify_cva6
from scripts.oracle_cva6_boot_signature import image
from scripts.oracle_ibex_core_inventory import REVISION as IBEX_REVISION
from scripts.oracle_ibex_data_delay import DELAYS, verify as verify_ibex

REPOSITORY = "Antoine310/scientist_parseur"
DESIGNS = {
    "cv32": ("CV32E40P", "cv32e40p_core", "openhwfoundation/cv32e40p", CV32_REVISION,
             "PR65 integer core, direct OBI memory profile."),
    "cva6": ("CVA6", "cva6", "openhwfoundation/cva6", PINS["."],
             "cv64a6_imafdc_sv39 and aligned AXI word accesses."),
    "ibex": ("Ibex", "ibex_core", "lowRISC/ibex", IBEX_REVISION,
             "Default RV32I Ibex core with the pinned external FF register file."),
}
LIMITS = ["Only the compared bus effects in the named directed program are qualified.",
          "Retirement, global correctness, and equivalent internal timing are unestablished."]


def read_boot(archive, design, revision=None):
    raw = archive.read("boot.result.json")
    report = json.loads(raw, object_pairs_hook=strict_object)
    if design == "cva6":
        require(report["configuration"] == CONFIG64 and report["commits"] == PINS, "CVA6 RTL profile")
        oracle, delays, argument = verify_cva6, READ_DELAYS, "data_latency"
        fixture = "tests/fixtures/cva6_boot_signature.sv"
        delay_field = "data_latency"
    else:
        require(design == "ibex" and report["revision"] == IBEX_REVISION, "Ibex RTL profile")
        oracle, delays, argument = verify_ibex, DELAYS, "delay"
        fixture = "tests/fixtures/ibex_boot_signature.sv"
        delay_field = "data_delay"
    if revision is not None:
        require(sha256(source_bytes(revision, fixture)).hexdigest() == report["fixture_sha256"], "fixture SHA256")
    require(report["verilator"].startswith("Verilator 5.040 "), "pinned tool version")

    cases = {}
    for program, words in PROGRAMS.items():
        expected = [list(row) for row in interpret(words)[0]]
        for delay in delays:
            key = f"{program}-latency{delay}"
            case = report["cases"][key]
            transcript = archive.read(f"{key}.log")
            data = archive.read(f"{key}.hex")
            require(data == image(words) and sha256(data).hexdigest() == case["program_sha256"]
                    and sha256(transcript).hexdigest() == case["trace_sha256"], "firmware or transcript SHA256")
            rebuilt = oracle(transcript.decode(), words, **{argument: delay})
            require(all(case.get(name) == value for name, value in rebuilt.items())
                    and rebuilt[delay_field] == delay, "published memory receipt differs from the trace")
            observed = rebuilt["data_transactions"] if design == "ibex" else [
                [row["type"], row["address"], row["word"], 15] for row in rebuilt["transactions"]
            ]
            require(observed == expected, "cross-core ISA effects")
            cases[key] = (program, delay, observed)
    return raw, cases


def read_cv32(archive, revision, official):
    report = named(archive, "pr204/", "/summary.json")
    reconstructed = audit_cpu(archive, 204, revision, official)["204"]
    cases = {}
    for program, words in PROGRAMS.items():
        key = f"{program}-direct"
        data = reconstructed[key]["data_transactions"]
        require(data == [list(row) for row in interpret(words)[0]], "cross-core CV32E40P ISA effects")
        cases[key] = (program, None, data)
    return report, archive.read(report), cases


def make_item(design, key, case, provenance):
    name, component, repository, revision, configuration = DESIGNS[design]
    program, delay, transactions = case
    _, address, value, mask = transactions[-1]
    assumptions = [configuration, "Program words and enabled data bytes are fixed by the shared #204 oracle."]
    if delay is not None:
        assumptions.append(f"The bench schedules the single load response exactly {delay} cycles after acceptance.")
    return {
        "id": f"{design}.memory-pr204.{key}",
        "subject": {"design": name, "component": component, "repository": repository, "revision": revision},
        "kind": "trace_field_comparison", "verdict": "matched",
        "claim": f"{program} has the expected ordered aligned word-memory effects and terminal store.",
        "scope": "A reconciled simulation trace for one fixed program and memory profile.",
        "assumptions": assumptions, "limits": LIMITS,
        "metrics": {"transactions": len(transactions), "load_operations": 1, "store_operations": 2,
                    "terminal_address": address, "terminal_word": value, "terminal_byte_mask": mask,
                    **({"configured_load_response_cycles": delay} if delay is not None else {})},
        "provenance": {**provenance, "pointer": f"/cases/{key}"},
    }


def build(inputs, archives, official):
    require(__debug__, "the CV32E40P replay requires enabled oracle assertions")
    require(isinstance(inputs, dict) and inputs.keys() == DESIGNS.keys(), "supply three explicit core receipts")
    items = []
    with ExitStack() as opened:
        used = set()
        for design in DESIGNS:
            record = inputs[design]
            require(fields(record, "artifact_id run_id revision archive_sha256")
                    and hex_digest(record["revision"], 40)
                    and hex_digest(record["archive_sha256"], 64)
                    and all(type(record[k]) is int and record[k] > 0 for k in ("artifact_id", "run_id")),
                    "invalid archive metadata")
            artifact = record["artifact_id"]
            require(artifact in archives and artifact not in used, "missing or repeated core archive")
            used.add(artifact)
            path = archives[artifact]
            require(path.is_file(), "external archive type")
            stream = opened.enter_context(path.open("rb"))
            require(os.fstat(stream.fileno()).st_size <= MAX_ARCHIVE_BYTES
                    and _stream_sha(stream) == record["archive_sha256"], "external archive SHA256")
            archive = opened.enter_context(ZipFile(stream))
            members = archive.infolist()
            require(len(members) <= MAX_MEMBERS and sum(m.file_size for m in members) <= MAX_EXPANDED_BYTES
                    and len({m.filename for m in members}) == len(members), "archive member budget or ambiguity")
            if design == "cv32":
                member, raw, cases = read_cv32(archive, record["revision"], official)
            else:
                member = "boot.result.json"
                raw, cases = read_boot(archive, design, record["revision"])
            provenance = {**record, "repository": REPOSITORY, "report": member,
                          "report_sha256": sha256(raw).hexdigest()}
            items.extend(make_item(design, key, case, provenance) for key, case in cases.items())
        require(used == archives.keys(), "unexpected archive binding")
    record = {"schema_version": 1, "items": items}
    validate(record)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", required=True, type=Path)
    parser.add_argument("--archive", required=True, action="append", metavar="ID=ZIP")
    parser.add_argument("--official-cv32", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    official = args.official_cv32.resolve()
    require(not args.output.resolve().is_relative_to(official), "output inside official RTL")
    archives = archive_args(args.archive)
    metadata = json.loads(args.metadata.read_bytes(), object_pairs_hook=strict_object)
    result = build(metadata, archives, official)
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(json.dumps(verify_catalog(args.output, archives), indent=2))


if __name__ == "__main__":
    main()
