"""Project two certified OpenTitan archives into the scoped MCP catalog."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import require, validate
from rtlprep.evidence_verify import strict_object, verify_catalog
from scripts.audit_rtlprep_archives import source_bytes
from scripts.check_opentitan_arbiters import checked_inputs
from scripts.oracle_opentitan_arbiter_sim import WIDTHS, fixed_choices, fixed_vectors, negative_control, verify
from scripts.oracle_opentitan_arbiters import FIXED, PPC, REVISION
from scripts.oracle_opentitan_ppc_sim import choices as ppc_choices, vectors as ppc_vectors

REPOSITORY = "Antoine310/scientist_parseur"
SIM = (277, "14a4fb2dc138bd77323b237bdd970ceb7af0456e", 48315395682, 16290719949,
       "e4bfb838abc70ac445a7820d2d78b9f3b4bc01926069678377d980805e133190")
FORMAL = (278, "d3301b2f91b0e3631cf7f55adf53ece136b1de83", 48315681833, 16292382685,
          "aff767a75e0d9efed448fef62a52361465074b015482a71179ed31166d6f0af1")
MODEL = (
    "After the initial reset, scan cyclically from cursor zero. With a valid selection, the cursor "
    "advances past the selected index on acceptance and is set to the selected index when stalled. "
    "With no requests the cursor is unchanged. Grant is one-hot at the selected index on acceptance "
    "and zero otherwise. The selected payload is the current input of that index."
)


def run_report(archive, location, proof):
    member = "opentitan-ppc-formal.json" if proof else "simulation.json"
    fixture = "opentitan_arbiter_formal.sv" if proof else "opentitan_arbiter_probe.sv"
    _, head, run, artifact, digest = location
    require(len(archive.namelist()) == len(set(archive.namelist())) and archive.testzip() is None,
            "OpenTitan ZIP integrity")
    raw = archive.read(member)
    report = json.loads(raw, object_pairs_hook=strict_object)
    actual_fixture = source_bytes(head, f"tests/fixtures/{fixture}")
    require(report["revision"] == REVISION and report["fixture_sha256"] == sha256(actual_fixture).hexdigest(),
            "OpenTitan source and fixture identity")
    return report, {"repository": REPOSITORY, "revision": head, "run_id": run, "artifact_id": artifact,
                    "archive_sha256": digest, "report": member, "report_sha256": sha256(raw).hexdigest()}


def item(component, label, n, kind, verdict, claim, assumptions, limits, metrics, provenance, pointer):
    return {
        "id": f"opentitan.{component}.n{n}.{label}",
        "subject": {"design": "OpenTitan", "component": component, "repository": "lowRISC/opentitan", "revision": REVISION},
        "kind": kind, "verdict": verdict, "claim": claim, "scope": f"N={n}, DW=8, EnDataPort=1, pinned upstream RTL.",
        "assumptions": assumptions, "limits": limits, "metrics": metrics,
        "provenance": {**provenance, "pointer": pointer},
    }


def observations(archive, report, source):
    profiles = report["profiles"]
    require(report["scope"] == "directed_opentitan_arbiter_port_comparison"
            and report["verilator"].startswith("Verilator 5.040 ")
            and set(profiles) == {f"{kind}-n{n}" for kind in ("fixed", "ppc") for n in WIDTHS},
            "OpenTitan simulation scope")
    items = []
    for mode, component, inputs, oracle in (
        ("fixed", FIXED, fixed_vectors, fixed_choices), ("ppc", PPC, ppc_vectors, ppc_choices)
    ):
        for n in WIDTHS:
            name = f"{mode}-n{n}"
            trace = archive.read(f"{name}.log")
            vectors = archive.read(f"{name}.vectors")
            issued = profiles[name]
            expected = inputs(n)
            require([tuple(int(word, 16) for word in line.split()) for line in vectors.decode().splitlines()] == expected,
                    "OpenTitan issued vector inventory")
            require((sha256(trace).hexdigest(), sha256(vectors).hexdigest()) ==
                    (issued["trace_sha256"], issued["vectors_sha256"]), "OpenTitan trace/vector digest")
            actual = verify(trace.decode(), expected, n, oracle)
            require(issued["request_ports"] == n and all(actual[k] == issued[k] for k in actual)
                    and issued["negative_control"] == negative_control(trace.decode(), expected, n, oracle),
                    "OpenTitan trace oracle disagreement")
            claim = ("Valid, grant, selected index and selected payload agree with fixed low-index priority on all directed vectors."
                     if mode == "fixed" else
                     "The traces match cyclic arbitration, including retained selection during stall, wraparound and reset.")
            items.append(item(component, "ports", n, "simulation_observation", "observed", claim,
                              ["Verilator 5.040, binary sampled inputs and directed payloads."],
                              ["Index and payload are unqualified with no valid request.",
                               "The observation is limited to the listed port vectors."],
                              actual, source, f"/profiles/{name}"))
    return items


def proofs(archive, report, source):
    require(report["scope"] == "ppc_local_port_equivalence_and_conditional_hold"
            and report["assumption"] == "reset asserted at the initial clock sample"
            and report["solver"] == "SBY smtbmc Bitwuzla" and report["depth"] == 6, "OpenTitan formal scope")
    results = report["results"]
    require(set(results) == {f"{mode}-n{n}" for n in WIDTHS for mode in ("prove", "cover")} | {"mutated-reference"},
            "OpenTitan formal task inventory")
    for label, row in results.items():
        mutation = label == "mutated-reference"
        expected = "FAIL" if mutation else "PASS"
        mode = "bmc" if mutation else label.split("-")[0]
        n = 3 if mutation else int(label.rsplit("n", 1)[1])
        log = archive.read(f"{label}/logfile.txt")
        task = archive.read(f"{label}.sby")
        require((row["mode"], row["request_ports"], row["status"], row["reference_mutated"]) ==
                (mode, n, expected, mutation)
                and archive.read(f"{label}/status").decode().split()[0] == expected
                and f"-G N={n} -G Mutate={int(mutation)} ".encode() in task, "OpenTitan proof identity")
        witnesses = row["witnesses"]
        if mode == "prove":
            require(not witnesses and b"successful proof by k-induction" in log, "OpenTitan induction")
        else:
            require(len(witnesses) == 1, "OpenTitan witness inventory")
            witness, = witnesses
            filename = "trace.vcd" if mutation else "trace0.vcd"
            require(witness["path"] == f"{label}/engine_0/{filename}"
                    and sha256(archive.read(witness["path"])).hexdigest() == witness["sha256"]
                    and (b"Assert failed" if mutation else b"Reached cover statement") in log,
                    "OpenTitan witness or model mutation")
    entries = []
    for n in WIDTHS:
        assumptions = ["Reset asserted at the first sampled edge. Symbolic binary request, ready and payload inputs."]
        entries.append(item(PPC, "cursor", n, "formal_proof", "proved",
                            "Induction proves port equivalence with a cyclic cursor model. " + MODEL,
                            assumptions, ["Port assertions are qualified after reset.",
                                          "Retained selection is conditional on the stalled requester remaining asserted.",
                                          "Index and payload are unqualified without a request.",
                                          "System fairness and unreviewed parameterizations are outside the contract."],
                            {}, source, f"/results/prove-n{n}"))
        entries.append(item(PPC, "stall-witness", n, "formal_cover", "witnessed",
                            "A cover trace reaches a ready cycle retaining a higher index while index zero first becomes requested.",
                            assumptions, ["The claim is existential for this harness and profile."],
                            {"witnesses": 1}, source, f"/results/cover-n{n}"))
    return entries


def build(sim, formal, source_root):
    for path, ref in ((sim, SIM), (formal, FORMAL)):
        require(path.is_file() and path.stat().st_size <= 1024 * 1024 and file_sha(path) == ref[-1],
                "OpenTitan archive SHA256")
    _, pins = checked_inputs(source_root)
    items = []
    for path, ref, proof in ((sim, SIM, False), (formal, FORMAL, True)):
        with ZipFile(path) as archive:
            report, source = run_report(archive, ref, proof)
            require(report["pins"] == pins, "OpenTitan raw source pins")
            items.extend(proofs(archive, report, source) if proof else observations(archive, report, source))
    catalog = {"schema_version": 1, "items": items}
    validate(catalog)
    return catalog


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("simulation", "formal", "source-root", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.source_root.resolve()), "output within official checkout")
    catalog = build(args.simulation, args.formal, args.source_root.resolve())
    with args.out.open("x") as stream:
        json.dump(catalog, stream, indent=2)
        stream.write("\n")
    receipt = verify_catalog(args.out, {SIM[3]: args.simulation, FORMAL[3]: args.formal})
    print(json.dumps({key: receipt[key] for key in ("catalog_sha256", "verified_items")}, indent=2))


if __name__ == "__main__":
    main()
