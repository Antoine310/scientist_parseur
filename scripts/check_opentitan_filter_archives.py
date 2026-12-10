"""Independently reconcile the OpenTitan filter simulation and formal archives."""
from hashlib import sha1, sha256
from itertools import product
import json
from pathlib import Path
import re

from rtlprep.evidence_catalog import require
from rtlprep.evidence_verify import strict_object
from scripts.audit_rtlprep_archives import source_bytes
from scripts.oracle_controller_formal_pr199 import witness_values
from scripts.oracle_opentitan_filter import PINS, REVISION, SOURCE, WINDOWS

SIM_SCOPE = "binary_synchronous_filter_port_observations"
FORMAL_SCOPE = "binary_synchronous_filter_port_equivalence"


def read_report(archive, head, *, formal):
    stem = "formal" if formal else "probe"
    fixture = f"opentitan_filter_{stem}.sv"
    member = "filter-formal.json" if formal else "filter-simulation.json"
    members = archive.namelist()
    require(len(members) == len(set(members)) and archive.testzip() is None, "filter ZIP integrity")
    raw = archive.read(member)
    report = json.loads(raw, object_pairs_hook=strict_object)
    fixture_bytes = source_bytes(head, f"tests/fixtures/{fixture}")
    require(report["revision"] == REVISION and report["pins"] == PINS
            and report["fixture_sha256"] == sha256(fixture_bytes).hexdigest(),
            "filter source or fixture identity")
    if formal:
        rtl = archive.read(f"inputs/{Path(SOURCE).name}")
        blob = sha1(f"blob {len(rtl)}\0".encode() + rtl).hexdigest()
        require(blob == PINS[SOURCE] and archive.read(f"inputs/{fixture}") == fixture_bytes,
                "filter archived proof inputs")
    return report, member, sha256(raw).hexdigest()


def expected_vectors(window):
    for alternating in (False, True):
        for word in product((0, 1), repeat=window + 2):
            yield (0, 1, 0)
            for i, value in enumerate(reversed(word)):
                yield (1, int(not alternating or i % 2 == 0), value)
    yield (0, 1, 0)
    yield from [(1, 0, 1)] * window
    yield from [(1, 1, 0)] * window


def check_trace(archive, name, window, row):
    trace = archive.read(f"{name}.log")
    vectors = archive.read(f"{name}.vectors")
    require((sha256(trace).hexdigest(), sha256(vectors).hexdigest()) ==
            (row["trace_sha256"], row["vectors_sha256"]), "filter trace/vector digest")
    drives = [tuple(map(int, line.split())) for line in vectors.decode().splitlines()]
    require(drives == list(expected_vectors(window)), "filter vector inventory")
    records = [line.split() for line in trace.decode().splitlines() if line.startswith(("FILTER ", "FILTER_DONE "))]
    require(len(records) == len(drives) + 1 and records[-1] == ["FILTER_DONE", str(len(drives))],
            "filter sample population")
    history = [0] * window
    output = transitions = resets = bypasses = 0
    for i, ((reset_n, enabled, sample), record) in enumerate(zip(drives, records[:-1], strict=True)):
        if not reset_n:
            history = [0] * window
            output = 0
        before = output if enabled else sample
        if reset_n:
            history = [*history[1:], sample]
            if history == [sample] * window:
                output = sample
        after = output if enabled else sample
        expected = ["FILTER", *map(str, (i, reset_n, enabled, sample, before, after))]
        require(record == expected, "filter independent port comparison")
        transitions += before != after
        resets += not reset_n
        bypasses += not enabled
    metrics = {"vectors": len(drives), "observations": 2 * len(drives), "reset_vectors": resets,
               "bypass_vectors": bypasses, "observed_output_transitions": transitions}
    require(row["cycles"] == window and all(row[name] == value for name, value in metrics.items())
            and row["negative_control"] == "incorrect_output_refused", "filter reported comparison")
    return metrics


def check_simulation(archive, report):
    profiles = report["profiles"]
    require(report["scope"] == SIM_SCOPE and report["verilator"].startswith("Verilator 5.040 ")
            and set(profiles) == {f"cycles-{n}" for n in WINDOWS}, "filter simulation scope")
    return {n: check_trace(archive, f"cycles-{n}", n, profiles[f"cycles-{n}"]) for n in WINDOWS}


def check_witness(trace, window, mutant):
    names = ("reset_n", "enable", "sample", "output_value")
    scope = ("opentitan_filter_formal",)
    rows = witness_values(trace.decode(), scope, (*names, "level") if mutant else names)
    require(rows[0]["reset_n"] == 0, "filter witness initial reset")
    if mutant:
        require(any(row["enable"] and row["output_value"] != row["level"] for row in rows[1:]),
                "filter mutant does not disagree at the output")
    else:
        ports = [tuple(row[k] for k in names) for row in rows]
        require(any(ports[i] == (1, 1, 0, 1) and ports[i-window:i] == [(1, 0, 1, 1)] * window
                    for i in range(window, len(ports))), "filter witness lacks the bypass training sequence")


def check_formal(archive, report):
    expected = {f"{mode}-cycles-{n}": (mode, n, False)
                for n in WINDOWS for mode in ("prove", "cover")}
    expected["mutated-reference"] = ("bmc", 3, True)
    results = report["results"]
    require(report["scope"] == FORMAL_SCOPE and report["depth"] == 8
            and report["solver"] == "SBY smtbmc Bitwuzla"
            and report["assumption"] == "reset asserted at the initial clock sample"
            and set(results) == set(expected), "filter formal scope and population")
    for label, (mode, window, mutant) in expected.items():
        row = results[label]
        status = "FAIL" if mutant else "PASS"
        config = archive.read(f"{label}.sby").decode()
        require((row["mode"], row["cycles"], row["reference_mutated"], row["status"]) ==
                (mode, window, mutant, status)
                and archive.read(f"{label}/status").decode().split()[0] == status
                and f"\nmode {mode}\ndepth 8\n" in config
                and "\nsmtbmc bitwuzla\n" in config
                and f"-G Cycles={window} -G Mutate={int(mutant)} " in config, "filter proof task identity")
        log = archive.read(f"{label}/logfile.txt")
        if mode == "prove":
            require(row["witnesses"] == [] and b"successful proof by k-induction" in log, "filter induction")
            continue
        file = "trace.vcd" if mutant else "trace0.vcd"
        path = f"{label}/engine_0/{file}"
        trace = archive.read(path)
        message = b"Assert failed" if mutant else b"Reached cover statement"
        require(row["witnesses"] == [{"path": path, "sha256": sha256(trace).hexdigest()}]
                and b"$enddefinitions" in trace and message in log
                and re.search(rb"DONE \(" + status.encode() + rb", rc=[02]\)", log),
                "filter witness or mutation")
        check_witness(trace, window, mutant)
