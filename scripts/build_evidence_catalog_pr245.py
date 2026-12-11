"""Project audited archives of main at the #244 merge into the MCP catalog."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import require, validate
from scripts.audit_rtlprep_archives import audit_rvfi_observations, named, source_bytes
from scripts.cv32e40p_pr63 import COMMIT as CV32_REVISION

REPOSITORY = "Antoine310/scientist_parseur"
REVISION = "9a67b7fb15938e166bfd4dec3f7850fe34236bf7"
RUN = 48037252921
ARCHIVES = {
    "member": (16158971016, "9143d871b7272412337f334b6e4eecf3fab8df5624738ec91710c0f9c01e1e7d"),
    "formal": (16156534078, "ec9e0dc2bf9958371e48adabe7e1c5cf876e240c56b3d80121a26c5e1f8766e0"),
    "cva6": (16158526294, "a6cc3b1cc0a9cadbe6d84fa4dd4287d9b97cad40881ca494de2739b339685c08"),
}
CVA6_REVISION = "742dc82a0c706e0a3bfb98b709fd3ee06d50d12a"


def checked_archive(path, key):
    require(file_sha(path) == ARCHIVES[key][1], f"{key} archive SHA256")
    archive = ZipFile(path)
    if len(archive.namelist()) != len(set(archive.namelist())) or archive.testzip() is not None:
        archive.close()
        raise ValueError(f"{key} archive failed ZIP integrity checks")
    return archive


def report(archive, key, member):
    artifact, digest = ARCHIVES[key]
    raw = archive.read(member)
    return json.loads(raw), {
        "repository": REPOSITORY, "revision": REVISION, "run_id": RUN, "artifact_id": artifact,
        "archive_sha256": digest, "report": member, "report_sha256": sha256(raw).hexdigest(),
    }


def item(id, component, kind, verdict, claim, scope, assumptions, limits, metrics, provenance, pointer,
         *, cva6=False):
    rtl = ("CVA6", "openhwfoundation/cva6", CVA6_REVISION) if cva6 else (
        "CV32E40P", "openhwfoundation/cv32e40p", CV32_REVISION)
    return {
        "id": id, "subject": dict(zip(("design", "repository", "revision"), rtl), component=component),
        "kind": kind, "verdict": verdict, "claim": claim, "scope": scope, "assumptions": assumptions,
        "limits": limits, "metrics": metrics, "provenance": dict(provenance, pointer=pointer),
    }


def lsu(archive):
    name = named(archive, "pr237-formal/", "/summary.json")
    data, source = report(archive, "formal", name)
    require(data["upstream_commit"] == CV32_REVISION, "LSU upstream revision")
    task = data["tasks"]["prove"]
    log = archive.read(name.rsplit("/", 1)[0] + "/prove/console.log")
    require(task["sby_status"] == "PASS" and b"successful proof by k-induction" in log, "LSU induction")
    return item(
        "cv32e40p.lsu.split-load", "cv32e40p_load_store_unit", "formal_proof", "proved",
        "Arithmetic reference and RTL load data agree under the split-load harness.",
        "Pinned LSU with PULP_OBI=0 and TRANS_STABLE=1. Word offsets 1–3 and signed/unsigned halfword at offset 3.",
        data["assumptions"], ["Local LSU property. No CPU retirement or system atomicity conclusion."],
        {}, source, "/tasks/prove",
    )


def counter(archive):
    from scripts.oracle_core_counter_memory_pr242 import PROGRAMS, verify

    name = named(archive, "pr242/", "/summary.json")
    data, source = report(archive, "member", name)
    timelines = []
    for key, case in data["cases"].items():
        program, mode = key.rsplit("-", 1)
        raw = archive.read(name.rsplit("/", 1)[0] + "/" + case["transcript"])
        require(sha256(raw).hexdigest() == case["transcript_sha256"], "counter transcript SHA256")
        timeline = verify(raw.decode(), program, PROGRAMS[program], mode == "stalled")["target_timeline"]
        require(timeline == case["target_timeline"], "counter oracle timeline")
        timelines.append(timeline)
    require(len(timelines) == 8 and all(
        t["admission"] + 1 == t["counter_edge"] < t["first_response"] < t["final_response"]
        for t in timelines
    ), "counter chronology")
    return item(
        "cv32e40p.core.minstret-split-load", "cv32e40p_core", "simulation_observation", "observed",
        "The enabled minstret counter increments before the final split-load response. The inhibited controls stay constant at that edge.",
        "Eight directed trajectories with enabled/inhibited counting and direct/stalled response profiles.",
        ["The counter sample is attributed to the target load by the ID and response trace oracle."],
        ["Architectural retirement is unobserved by this bench."],
        {"cases": len(timelines), "increment_cases": sum(t["delta"] == 1 for t in timelines)},
        source, "/cases",
    )


def rvfi(archive):
    name = named(archive, "pr244/", "/summary.json")
    _, source = report(archive, "member", name)
    cases = audit_rvfi_observations(archive, REVISION)
    rows = sum(len(case["ordered_rows"]) for case in cases.values())
    memory = [entry for case in cases.values() for entry in case["memory_field_observations"]]
    metrics = {"trajectories": len(cases)}
    assumptions = ["Official monitor in the #244 Verilator bench with the eight directed exception and NOP trajectories."]
    limits = ["The comparison does not establish architectural retirement or RVFI compliance."]
    entries = [
        ("instructions", "matched", "PC, instruction encoding, order and illegal-trap indication agree with the ISA sequence, with terminal-loop repeats.",
         {"rows": rows}),
        ("memory-addresses", "matched", "Memory addresses agree with the EX/LSU records. The row arrives one cycle after the OBI response.",
         {"operations": len(memory)}),
        ("load-register-results", "matched", "The load destination and register value agree with the reference records.",
         {"loads": sum(row["expected_masks"][0] != 0 for row in memory)}),
        ("memory-masks", "discrepant", "RVFI read and write masks are reversed relative to the operation direction established by OBI and the ISA.",
         {"operations": len(memory), "inversions": sum(r["observed_masks"] == r["expected_masks"][::-1] for r in memory)}),
        ("pc-next-stop-cycle", "unqualified", "Next PC and stop-cycle fields stayed zero on all recorded rows.",
         {"rows_per_field": rows}),
        ("memory-data", "unqualified", "Read and write memory-data fields stayed zero on all recorded memory operations.",
         {"operations_per_field": len(memory)}),
    ]
    return [
        item(f"cv32e40p.rvfi.{key}", "cv32e40p_rvfi", "trace_field_comparison", verdict, claim,
             "Only the listed fields on the #244 directed corpus.", assumptions, limits,
             metrics | counts, source, "/cases")
        for key, verdict, claim, counts in entries
    ]


def cva6_ras(archive):
    data, source = report(archive, "cva6", "reset_formal.result.json")
    proof = data["tasks"]["ras_prove"]
    cover = data["tasks"]["ras_cover"]
    require(proof["sby_status"] == cover["sby_status"] == "PASS" and
            b"successful proof by k-induction" in archive.read("ras_prove/work/logfile.txt"),
            "RAS proof and cover")
    for mode, verdict in (("prove", b"PASS"), ("cover", b"PASS"), ("mutant", b"FAIL")):
        require(archive.read(f"ras_{mode}/work/status").split()[0] == verdict, f"RAS {mode} log status")
    require(proof["source_sha256"]["ras.sv"] ==
            "27d447b38c9ac3b8523c15c2e20545f0992b3361633f1897e23acff169bd8cf4", "RAS source SHA256")
    for fixture in ("ras_formal_properties.sv", "ras_formal_probe.sv"):
        require(proof["source_sha256"][fixture] ==
                sha256(source_bytes(REVISION, f"tests/fixtures/cva6/{fixture}")).hexdigest(), fixture)
    traces = cover["traces"]
    require(len(set(traces)) == len(traces) == 3 and
            all(b"$enddefinitions" in archive.read(f"ras_cover/{path}") for path in traces),
            "RAS cover VCD inventory")
    mutant = data["tasks"]["ras_mutant"]
    require(mutant["status"] == "expected_counterexample" and len(mutant["traces"]) == 1 and
            b"$enddefinitions" in archive.read("ras_mutant/" + mutant["traces"][0]), "RAS mutant witness")
    scope = "Pinned CVA6 RAS in the RV32 configuration with two entries."
    limits = ["Formal model of the local state. Physical reset timing and frontend integration remain outside the scope."]
    return [
        item("cva6.ras.state-transition", "ras", "formal_proof", "proved",
             "RAS top and two entries agree with the independent reset/flush/push/pop state model by induction.",
             scope, data["assumptions"], limits, {}, source, "/tasks/ras_prove", cva6=True),
        item("cva6.ras.controls", "ras", "formal_cover", "witnessed",
             "There are witnesses for simultaneous push/pop in an active stack, flush with push, and hold.",
             scope, data["assumptions"], limits, {"witnesses": len(traces)}, source, "/tasks/ras_cover", cva6=True),
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in (*ARCHIVES, "out"):
        parser.add_argument("--" + key, required=True, type=Path)
    args = parser.parse_args()
    require(__debug__, "historical audit requires enabled assertions")
    with (checked_archive(args.member, "member") as m, checked_archive(args.formal, "formal") as f,
          checked_archive(args.cva6, "cva6") as c):
        catalog = {"schema_version": 1, "items": [lsu(f), counter(m), *rvfi(m), *cva6_ras(c)]}
    validate(catalog)
    args.out.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
