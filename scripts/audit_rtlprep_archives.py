"""Independently replay archived RTLPrep contracts from PR191 through PR218."""
import argparse
import json
from pathlib import Path
import re
import subprocess
from zipfile import ZipFile

from hashlib import sha256
from rtlprep.census_query import file_sha

ROOT = Path(__file__).resolve().parents[1]
FORMAL = {191: "writer_decode_dispatch_pr191", 192: "writer_decode_guards_formal_pr192",
          193: "writer_decode_initial_formal_pr193", 194: "writer_decode_initial_formal_pr193",
          195: "writer_decode_initial_formal_pr193", 196: "writer_local_last_formal_pr196",
          200: "writer_flush_last_pr200", 201: "writer_flush_last_pr200"}
STAGES = {191: (178, 190), 192: (178, 191), 193: (178, 191, 192), 194: (178, 190, 191, 192, 193),
          195: (178,), 196: (178, 194, 195), 197: (195,), 198: (196, 197),
          200: (178, 189, 194, 195), 201: (178, 194, 195, 197, 200)}


def named(archive, prefix, suffix, contains=""):
    p, = [name for name in archive.namelist()
          if name.startswith(prefix) and name.endswith(suffix) and contains in name]
    return p


def obj(archive, name):
    return json.loads(archive.read(name))


def case(archive, pr, design):
    path = named(archive, f"pr{pr}/", "/summary.json")
    s = obj(archive, path)
    assert s["status"] == "passed"
    c = s["cases"][design]
    raw = archive.read(path.rsplit("/", 1)[0] + "/" + c["detail_file"])
    assert sha256(raw).hexdigest() == c["detail_sha256"]
    return c, json.loads(raw)


def source_bytes(revision, path):
    return subprocess.check_output(["git", "show", f"{revision}:{path}"], cwd=ROOT)


def audit_divider(archive, revision, official, *, formal):
    from scripts.cv32e40p_pr63 import COMMIT, blob_bytes
    from scripts.oracle_divider_backpressure_pr217 import FORMAL_TOP, formal_witness, replay

    relative = "rtl/cv32e40p_alu_div.sv"
    pin = "a7449e01cf1c566838d6e3478c83f34cf66fe892"
    rtl = (official / relative).read_bytes()
    assert blob_bytes(rtl) == pin
    name = named(archive, "pr217-formal/" if formal else "pr217/", "/summary.json")
    root = name.rsplit("/", 1)[0]
    report = obj(archive, name)
    assert report["status"] == "passed" and report["upstream_commit"] == COMMIT
    assert report["scope"] == "standalone_divider_output_backpressure"
    assert report["official_git_blobs"] == {relative: pin}
    assert report["parameters"] == {"C_WIDTH": 32, "C_LOG_WIDTH": 6}
    if not formal:
        sim = report["simulation"]
        log = archive.read(root + "/simulation.log")
        bench = source_bytes(revision, "tests/fixtures/divider_backpressure_pr217.sv")
        assert sim["bench_sha256"] == sha256(bench).hexdigest()
        assert sim["simulation_log_sha256"] == sha256(log).hexdigest()
        assert sim["build_log_sha256"] == sha256(archive.read(root + "/build.log")).hexdigest()
        assert sim["verilator"].startswith("Verilator 5.040 ")
        evidence = replay(log.decode())
        assert all(sim[key] == value for key, value in evidence.items())
        return evidence

    assert report["assumptions"] == ["reset_asserted_initially", "clock_stable_when_reset_changes"]
    expected = {Path(relative).name: rtl}
    for stem in ("divider_backpressure_probe_pr217", FORMAL_TOP):
        expected[stem + ".sv"] = source_bytes(revision, "tests/fixtures/" + stem + ".sv")
    assert report["tasks"].keys() == {"prove", "cover", "bmc"}
    evidence = {}
    for mode, record in report["tasks"].items():
        folder = root + "/" + mode
        negative = mode == "bmc"
        status, code = ("FAIL", 2) if negative else ("PASS", 0)
        assert record["mode"] == mode and record["sby_status"] == status and record["returncode"] == code
        assert record["status"] == ("expected_counterexample" if negative else "passed")
        for file, data in expected.items():
            assert archive.read(folder + "/" + file) == data
            assert record["source_sha256"][file] == sha256(data).hexdigest()
        log = archive.read(folder + "/console.log")
        assert f"DONE ({status}, rc={code})".encode() in log
        if mode == "prove":
            assert b"successful proof by k-induction" in log and not record["traces"]
            evidence[mode] = "k-induction"
        else:
            witnesses = {trace: formal_witness(archive.read(folder + "/" + trace).decode(), negative)
                         for trace in record["traces"]}
            assert witnesses == record["witnesses"]
            expected_labels = {"mutant_drops_valid"} if negative else {
                "transfer_to_idle", "hold_nonzero_result_while_input_changes"}
            assert len(witnesses) == len(expected_labels) and set(witnesses.values()) == expected_labels
            evidence[mode] = witnesses
    return evidence


def audit_register_file(archive, revision, official, *, formal):
    from scripts.cv32e40p_pr63 import COMMIT, blob_bytes
    from scripts.oracle_register_file_pr220 import COVERS, MODES, MUTANT, PROBE, PROFILES, TOP, replay, witness
    from scripts.run_register_file_pr220 import ASSUMPTIONS, PIN, RTL, SCOPE, SIM
    from scripts.run_reset_formal_pr48 import config

    rtl = (official / RTL).read_bytes()
    assert blob_bytes(rtl) == PIN
    name = named(archive, "pr220-formal/" if formal else "pr220/", "/summary.json")
    root = name.rsplit("/", 1)[0]
    result = obj(archive, name)
    assert result["status"] == "passed" and result["scope"] == SCOPE
    assert result["upstream_commit"] == COMMIT and result["official_git_blobs"] == {RTL: PIN}
    assert result["parameters"] == [{"ADDR_WIDTH": 6, "DATA_WIDTH": 32, "FPU": fpu, "ZFINX": zfinx}
                                    for fpu, zfinx in PROFILES]
    if not formal:
        sim = result["simulation"]
        expected = {stem + ".sv": sha256(source_bytes(revision, f"tests/fixtures/{stem}.sv")).hexdigest()
                    for stem in (PROBE, SIM)}
        assert sim["fixture_sha256"] == expected and sim["verilator"].startswith("Verilator 5.040 ")
        for stem in ("simulation", "build"):
            assert sim[stem + "_log_sha256"] == sha256(archive.read(f"{root}/{stem}.log")).hexdigest()
        evidence = replay(archive.read(root + "/simulation.log").decode())
        assert all(sim[key] == value for key, value in evidence.items())
        return evidence
    assert result["assumptions"] == ASSUMPTIONS and result["tasks"].keys() == set(MODES)
    files = {Path(RTL).name: rtl, **{stem + ".sv": source_bytes(revision, f"tests/fixtures/{stem}.sv")
                                    for stem in (PROBE, TOP)}}
    facts = {}
    for mode, record in result["tasks"].items():
        directory = root + "/" + mode
        assert record["source_sha256"].keys() == files.keys()
        for file, contents in files.items():
            assert archive.read(directory + "/" + file) == contents
            assert record["source_sha256"][file] == sha256(contents).hexdigest()
        task_text = archive.read(directory + "/task.sby").decode()
        neg = mode == "bmc"
        top = TOP + ("_mutant" if neg else "")
        options = {"depth": 4, "engine": "bitwuzla"} if mode == "prove" else {}
        assert any(task_text == config(mode, list(files), top, plugin=plugin, slang_top=PROBE, **options)
                   for plugin in (False, True))
        verdict, code = ("FAIL", 2) if neg else ("PASS", 0)
        assert (record["mode"], record["sby_status"], record["returncode"]) == (mode, verdict, code)
        assert record["status"] == ("expected_counterexample" if neg else "passed")
        log = archive.read(directory + "/console.log")
        assert f"DONE ({verdict}, rc={code})".encode() in log
        if mode == "prove":
            assert b"successful proof by k-induction" in log and b"Solver: bitwuzla" in log and not record["traces"]
            facts[mode] = "k-induction"
        else:
            checked = {p: witness(archive.read(directory + "/" + p).decode(), neg) for p in record["traces"]}
            assert record["witnesses"] == checked
            assert set(checked.values()) == ({MUTANT} if neg else COVERS) and len(checked) == (1 if neg else 3)
            facts[mode] = checked
    return facts


def audit_forwarding_priority(archive, revision, official, *, formal):
    from scripts.cv32e40p_pr63 import COMMIT, EXTRA_BLOBS, PKG, blob_bytes
    from scripts.oracle_forwarding_priority_pr223 import PINS, replay
    from scripts.oracle_writer_inventory_pr195 import CONTROLLER
    from scripts.rtl_fixtures import load_lock
    from scripts.run_controller_formal_pr202 import input_widths
    from scripts.run_forwarding_priority_pr223 import BENCH, PROBE, SCOPE, TOP, generate, output_ports, witness

    name = named(archive, "pr223-formal/" if formal else "pr223/", "/summary.json")
    directory = name.rsplit("/", 1)[0]
    report = obj(archive, name)
    assert report["status"] == "passed" and report["scope"] == SCOPE and report["upstream_commit"] == COMMIT
    entry, = [e for e in load_lock() if e["repository"] == "openhwfoundation/cv32e40p"]
    pins = {PKG: entry["blobs"][PKG], CONTROLLER: EXTRA_BLOBS[CONTROLLER]}
    assert report["official_git_blobs"] == pins and report["inputs"] == list(PINS)
    assert report["parameters"] == {"COREV_CLUSTER": 0, "COREV_PULP": 0, "FPU": 0}
    expected = {}
    for key, blob in pins.items():
        rtl = (official / key).read_bytes()
        assert blob_bytes(rtl) == blob
        expected[Path(key).name] = rtl
    controller = expected[Path(CONTROLLER).name].decode()
    expected[PROBE + ".sv"] = generate(input_widths(controller), output_ports(controller)).encode()
    top = TOP if formal else BENCH
    expected[top + ".sv"] = source_bytes(revision, f"tests/fixtures/{top}.sv")
    assert report["files"].keys() == expected.keys() | ({"proof.log", "mutant.log"} if formal else {"simulation.log", "build.log"})
    for file, digest in report["files"].items():
        raw = archive.read(directory + "/" + file)
        assert sha256(raw).hexdigest() == digest
        if file in expected:
            assert raw == expected[file]
    if formal:
        log = archive.read(directory + "/proof.log")
        assert b"SAT proof finished - no model found: SUCCESS!" in log and b"-prove match 1" in log
        found = witness(archive.read(directory + "/mutant.log").decode())
        assert report["proof"] == "unsat_mismatch" and report["mutant"] == found
        return {"proof": report["proof"], "mutant": found}
    log = archive.read(directory + "/simulation.log")
    evidence = replay(log.decode())
    assert report["simulation"]["verilator"].startswith("Verilator 5.040 ")
    assert all(report["simulation"][key] == value for key, value in evidence.items())
    assert evidence["valuations"] == 1024 and evidence["valuations_changed_by_priority_mutant"] == 97
    return evidence


def audit_lsu_lanes(archive, revision, official, *, errors=False):
    from scripts.cv32e40p_pr63 import COMMIT, blob_bytes
    from scripts.oracle_lsu_byte_lanes_pr233 import witness
    from scripts.oracle_lsu_error_boundary_pr239 import core_boundary, witness as error_witness
    from scripts.cv32e40p_pr65 import CORE_PINS
    from scripts.run_lsu_byte_lanes_pr233 import CORE, ERROR_SCOPE, ERROR_TOP, PINS, SCOPE, TOP

    name = named(archive, "pr239-formal/" if errors else "pr233-formal/", "/summary.json")
    directory = name.rsplit("/", 1)[0]
    result = obj(archive, name)
    assert result["status"] == "passed" and result["upstream_commit"] == COMMIT
    pins = {**PINS, **({CORE: CORE_PINS[CORE]} if errors else {})}
    assert result["scope"] == (ERROR_SCOPE if errors else SCOPE) and result["official_git_blobs"] == pins
    assert result["parameters"] == {"PULP_OBI": 0, "TRANS_STABLE": 1} and result["reachability"] == "not_proven"
    top = ERROR_TOP if errors else TOP
    sources = {f"{top}.sv": source_bytes(revision, f"tests/fixtures/{top}.sv")}
    if errors:
        core = (official / CORE).read_bytes()
        assert blob_bytes(core) == pins[CORE] and result["core_boundary"] == core_boundary(core.decode())
    for key, blob in PINS.items():
        data = (official / key).read_bytes()
        assert blob_bytes(data) == blob
        sources[Path(key).name] = data
    assert result["files"].keys() == sources.keys() | {"proof.log", "mutant.log"}
    for file, digest in result["files"].items():
        data = archive.read(directory + "/" + file)
        assert sha256(data).hexdigest() == digest
        if file in sources:
            assert data == sources[file]
    proof, mutant = [archive.read(directory + "/" + file).decode() for file in ("proof.log", "mutant.log")]
    parameter = "MUTATE_RESPONSE_QUALIFICATION" if errors else "MUTATE_SECOND_MASK"
    assert f"-G {parameter}=0" in proof and "sat -verify -prove match 1" in proof
    assert "SAT proof finished - no model found: SUCCESS!" in proof and result["proof"] == "unsat_mismatch"
    assert f"-G {parameter}=1" in mutant and result["mutant"] == (error_witness if errors else witness)(mutant)
    return {"proof": result["proof"], "mutant": result["mutant"],
            **({"core_boundary": result["core_boundary"]} if errors else {})}


def audit_lsu_split(archive, revision, official, *, variant="serial"):
    from scripts.cv32e40p_pr63 import COMMIT, blob_bytes
    from scripts.oracle_lsu_split_formal_pr235 import MUTANT, PROBE, TOP, witness
    from scripts.run_lsu_byte_lanes_pr233 import PINS
    from scripts.run_lsu_split_formal_pr235 import DEPTH, PROFILES, VARIANTS
    from scripts.run_reset_formal_pr48 import config

    prefixes = {"serial": "pr235-formal/", "overlap": "pr236-formal/", "offsets": "pr237-formal/"}
    scope, assumptions, labels = VARIANTS[variant]
    name = named(archive, prefixes[variant], "/summary.json")
    root = name.rsplit("/", 1)[0]
    result = obj(archive, name)
    assert result["status"] == "passed" and result["upstream_commit"] == COMMIT
    assert result["scope"] == scope and result["official_git_blobs"] == PINS
    assert result["parameters"] == {"PULP_OBI": 0, "TRANS_STABLE": 1}
    assert result["profiles"] == PROFILES and result["assumptions"] == assumptions
    files = {}
    for key, blob in PINS.items():
        raw = (official / key).read_bytes()
        assert blob_bytes(raw) == blob
        files[Path(key).name] = raw
    for stem in (PROBE, TOP):
        files[stem + ".sv"] = source_bytes(revision, f"tests/fixtures/{stem}.sv")
    facts = {}
    assert result["tasks"].keys() == {"prove", "cover", "bmc"}
    for mode, record in result["tasks"].items():
        directory = root + "/" + mode
        negative = mode == "bmc"
        top = TOP + ("_" + variant if variant != "serial" else "") + ("_mutant" if negative else "")
        assert record["source_sha256"].keys() == files.keys()
        for label, raw in files.items():
            assert archive.read(directory + "/" + label) == raw
            assert record["source_sha256"][label] == sha256(raw).hexdigest()
        task = archive.read(directory + "/task.sby").decode()
        assert any(task == config(mode, list(files), top, plugin=plugin, slang_top=PROBE, depth=DEPTH)
                   for plugin in (False, True))
        verdict, code = ("FAIL", 2) if negative else ("PASS", 0)
        assert (record["mode"], record["sby_status"], record["returncode"]) == (mode, verdict, code)
        assert record["status"] == ("expected_counterexample" if negative else "passed")
        log = archive.read(directory + "/console.log")
        assert f"DONE ({verdict}, rc={code})".encode() in log
        if mode == "prove":
            assert b"successful proof by k-induction" in log and not record["traces"]
            facts[mode] = "k-induction"
        else:
            traces = {path: witness(archive.read(directory + "/" + path).decode(), negative, variant=variant) for path in record["traces"]}
            assert record["witnesses"] == traces and len(traces) == (1 if negative else len(labels))
            assert {r["label"] for r in traces.values()} == ({MUTANT} if negative else labels)
            facts[mode] = traces
    return facts


def audit_formal(archive, pr, revision, official):
    if pr >= 239:
        return {"lsu_error_boundary": audit_lsu_lanes(archive, revision, official, errors=True),
                "historical": audit_formal(archive, 238, revision, official)}
    if pr >= 237:
        return {"lsu_offsets": audit_lsu_split(archive, revision, official, variant="offsets"),
                "historical": audit_formal(archive, 236, revision, official)}
    if pr >= 236:
        return {"lsu_overlap": audit_lsu_split(archive, revision, official, variant="overlap"),
                "historical": audit_formal(archive, 235, revision, official)}
    if pr >= 235:
        return {"lsu_split": audit_lsu_split(archive, revision, official),
                "historical": audit_formal(archive, 234, revision, official)}
    if pr >= 233:
        return {"lsu_lanes": audit_lsu_lanes(archive, revision, official),
                "historical": audit_formal(archive, 232, revision, official)}
    if pr >= 223:
        return {"forwarding": audit_forwarding_priority(archive, revision, official, formal=True),
                "historical": audit_formal(archive, 222, revision, official)}
    if pr >= 220:
        return {"register_file": audit_register_file(archive, revision, official, formal=True),
                "historical": audit_formal(archive, 219, revision, official)}
    if pr >= 217:
        return {"divider": audit_divider(archive, revision, official, formal=True),
                "historical": audit_formal(archive, 216, revision, official)}
    if pr >= 209:
        from scripts.cv32e40p_pr63 import COMMIT, blob_bytes
        from scripts.oracle_controller_irq_pr209 import cover_case, mutant_case, source_oracle
        parent = audit_formal(archive, 208, revision, official)
        name = named(archive, "pr209-formal/", "/summary.json")
        base = name.rsplit("/", 1)[0]
        result = obj(archive, name)
        assert result["status"] == "passed" and result["upstream_commit"] == COMMIT
        assert result["scope"] == "pinned_interrupt_controller_nonsecure_profile"
        assert result["parameters"] == {"PULP_SECURE": 0}
        assert result["assumptions"] == ["reset_asserted_initially", "clock_stable_when_reset_changes"]
        assert result["cpu_reachability"] == "not_proven"
        pins = {"rtl/include/cv32e40p_pkg.sv": "319e790b62623d5daa0388cc92af1ce83aed61fc",
                "rtl/cv32e40p_int_controller.sv": "af8489e0f5a86bfdf246e6cc1df7b75eefe4694b"}
        assert result["official_git_blobs"] == pins
        expected = {}
        for path, digest in pins.items():
            data = (official / path).read_bytes()
            assert blob_bytes(data) == digest
            expected[Path(path).name] = data
        source_oracle(expected["cv32e40p_pkg.sv"].decode())
        for file in ("cv32e40p_irq_probe_pr209.sv", "cv32e40p_irq_properties_pr209.sv"):
            expected[file] = source_bytes(revision, f"tests/fixtures/{file}")
        assert set(result["tasks"]) == {"prove", "cover", "mask", "priority"}
        receipts = {}
        for key, record in result["tasks"].items():
            folder = base + "/" + key
            mode = key if key in ("prove", "cover") else "bmc"
            negative = mode == "bmc"
            assert record["mode"] == mode and record["sby_status"] == ("FAIL" if negative else "PASS")
            assert record["returncode"] == (2 if negative else 0)
            assert record["status"] == ("expected_counterexample" if negative else "passed")
            for file, data in expected.items():
                assert archive.read(folder + "/" + file) == data
                assert record["source_sha256"][file] == sha256(data).hexdigest()
            log = archive.read(folder + "/console.log")
            assert f"DONE ({record['sby_status']}, rc={record['returncode']})".encode() in log
            if key == "prove":
                assert b"successful proof by k-induction" in log and not record["traces"]
                receipts[key] = "k-induction"
            elif key == "cover":
                witnesses = {trace: cover_case(archive.read(folder + "/" + trace).decode())
                             for trace in record["traces"]}
                assert witnesses == record["witnesses"] and len(set(witnesses.values())) == 3
                receipts[key] = witnesses
            else:
                trace, = record["traces"]
                step = mutant_case(archive.read(folder + "/" + trace).decode(), key)
                assert step == record["first_violation"]
                receipts[key] = step
        return {"interrupts": receipts, "historical": parent}
    if pr >= 202:
        from scripts.cv32e40p_pr63 import COMMIT, blob_bytes
        from scripts.oracle_controller_formal_pr199 import cover_transition
        from scripts.oracle_controller_formal_pr202 import COVER_SCOPE, verify_mutant, verify_wiring
        aligned = audit_formal(archive, 201, revision, official)
        name = named(archive, "pr202-formal/", "/summary.json")
        base = name.rsplit("/", 1)[0]
        result = obj(archive, name)
        assert result["status"] == "passed" and result["upstream_commit"] == COMMIT
        assert result["scope"] == "pinned_controller_symbolic_binary_inputs"
        assert result["cpu_reachability"] == "not_proven" and result["symbolic_bits"] == 301
        assert result["assumptions"] == ["reset_asserted_initially", "clock_stable_when_reset_changes"]
        pins = {"rtl/include/cv32e40p_pkg.sv": "319e790b62623d5daa0388cc92af1ce83aed61fc",
                "rtl/cv32e40p_controller.sv": "d1c86d6c849e0cc4f41899f0db091866a1ed69ff"}
        assert result["official_git_blobs"] == pins
        property_code = source_bytes(revision, "tests/fixtures/controller_nba_events_pr202.sv")
        combos = {(c, p) for c in (0, 1) for p in (0, 1)}
        verified = {}
        for key, profile in result["profiles"].items():
            c, p, fpu = (profile["parameters"][k] for k in ("COREV_CLUSTER", "COREV_PULP", "FPU"))
            combos.remove((c, p))
            assert fpu == 0 and key == f"cluster{c}-pulp{p}"
            root = base + "/" + key
            probe_file, harness_file = "controller_nba_probe_pr202.sv", "controller_nba_harness_pr202.sv"
            probe, harness = (archive.read(root + "/" + path) for path in (probe_file, harness_file))
            assert harness.startswith(property_code + b"\n")
            verify_wiring(result["input_widths"], c, p, probe.decode(), harness.decode())
            expected = {probe_file: probe, harness_file: harness}
            for path, digest in pins.items():
                data = (official / path).read_bytes()
                assert blob_bytes(data) == digest
                expected[Path(path).name] = data
            assert profile["tasks"].keys() == {"prove", "cover", "bmc"}
            for mode, t in profile["tasks"].items():
                folder = root + "/" + mode
                verdict = "FAIL" if mode == "bmc" else "PASS"
                assert t["mode"] == mode and t["sby_status"] == verdict
                assert t["returncode"] == (2 if mode == "bmc" else 0)
                assert t["status"] == ("expected_counterexample" if mode == "bmc" else "passed")
                for file, data in expected.items():
                    assert archive.read(folder + "/" + file) == data
                    assert t["source_sha256"][file] == sha256(data).hexdigest()
                log = archive.read(folder + "/console.log")
                assert f"DONE ({verdict}, rc={t['returncode']})".encode() in log
                compilation = archive.read(folder + "/work/model/design.log")
                assert b"Warning: input port " not in compilation and b"is used but has no driver" not in compilation
                if mode == "prove":
                    assert b"successful proof by k-induction" in log and not t["traces"]
                elif mode == "cover":
                    transitions = {trace: cover_transition(archive.read(folder + "/" + trace).decode(), COVER_SCOPE)
                                   for trace in t["traces"]}
                    assert transitions == t["transitions"] and len(set(transitions.values())) == 3
                else:
                    trace, = t["traces"]
                    assert verify_mutant(archive.read(folder + "/" + trace).decode()) == t["first_violation"]
            verified[key] = {"proof": "k-induction", "cover": 3, "mutant": "FAIL_expected"}
        assert not combos
        return {"symbolic_profiles": verified, "historical": aligned}
    if pr >= 200:
        pinned = audit_formal(archive, 199, revision, official)
    if pr == 199:
        from scripts.cv32e40p_pr63 import COMMIT, blob_bytes
        from scripts.oracle_controller_formal_pr199 import cover_transition, verify_counterexample, verify_profile
        name = named(archive, "pr199-formal/", "/summary.json")
        base = name.rsplit("/", 1)[0]
        result = obj(archive, name)
        assert result["status"] == "passed" and result["upstream_commit"] == COMMIT
        assert result["scope"] == "pinned_controller_register_explicit_pin_profile"
        assert result["cpu_reachability"] == "not_proven" and result["initial_assumption"] == "reset_asserted"
        assert result["parameters"] == {"COREV_CLUSTER": 0, "COREV_PULP": 0, "FPU": 0}
        assert result["official_git_blobs"] == {"rtl/include/cv32e40p_pkg.sv": "319e790b62623d5daa0388cc92af1ce83aed61fc",
                                               "rtl/cv32e40p_controller.sv": "d1c86d6c849e0cc4f41899f0db091866a1ed69ff"}
        expected = {}
        for path, digest in result["official_git_blobs"].items():
            fixture = Path(path).name
            data = archive.read(base + "/prove/" + fixture)
            assert blob_bytes(data) == digest and data == (official / path).read_bytes()
            expected[fixture] = data
        for fixture in ("controller_nba_probe_pr199.sv", "controller_nba_properties_pr199.sv"):
            expected[fixture] = source_bytes(revision, "tests/fixtures/" + fixture)
        assert verify_profile(expected["cv32e40p_controller.sv"].decode(),
                              expected["controller_nba_probe_pr199.sv"].decode()) == result["profile"]
        assert result["tasks"].keys() == {"prove", "cover", "bmc"}
        for mode, t in result["tasks"].items():
            folder = base + "/" + mode
            verdict = "FAIL" if mode == "bmc" else "PASS"
            assert t["mode"] == mode and t["sby_status"] == verdict
            assert t["returncode"] == (2 if mode == "bmc" else 0)
            assert t["status"] == ("expected_counterexample" if mode == "bmc" else "passed")
            for file, data in expected.items():
                assert archive.read(folder + "/" + file) == data
                assert t["source_sha256"][file] == sha256(data).hexdigest()
            log = archive.read(folder + "/console.log")
            assert f"DONE ({verdict}, rc={t['returncode']})".encode() in log
            compilation = archive.read(folder + "/work/model/design.log")
            assert b"Warning: input port " not in compilation and b"is used but has no driver" not in compilation
            if mode == "prove":
                assert b"successful proof by k-induction" in log and not t["traces"]
            elif mode == "cover":
                transitions = {trace: cover_transition(archive.read(folder + "/" + trace).decode()) for trace in t["traces"]}
                assert transitions == t["transitions"] and len(set(transitions.values())) == 3
            else:
                trace, = t["traces"]
                verify_counterexample(archive.read(folder + "/" + trace).decode())
        return {"proof": "k-induction", "covers": sorted(result["tasks"]["cover"]["transitions"].values()),
                "mutant": "FAIL_expected", **result["profile"]}
    if pr in (197, 198):
        fixture = "controller_nba_formal_pr197.sv"
        fixture_bytes = source_bytes(revision, "tests/fixtures/" + fixture)
        name = named(archive, "pr197-formal/", "/summary.json")
        base = name.rsplit("/", 1)[0]
        result = obj(archive, name)
        assert result["status"] == "passed" and result["scope"] == "asynchronous_reset_register_fixture"
        assert result["tasks"].keys() == {"prove", "cover", "bmc"}
        for mode, t in result["tasks"].items():
            path = base + "/" + mode
            expected = "FAIL" if mode == "bmc" else "PASS"
            assert t["mode"] == mode and t["sby_status"] == expected
            assert (t["returncode"] != 0) == (mode == "bmc")
            assert t["status"] == ("expected_counterexample" if mode == "bmc" else "passed")
            assert archive.read(path + "/" + fixture) == fixture_bytes
            assert t["source_sha256"] == {fixture: sha256(fixture_bytes).hexdigest()}
            assert f"DONE ({expected}, rc={t['returncode']})".encode() in archive.read(path + "/console.log")
            assert len(t["traces"]) == int(mode != "prove")
            for trace in t["traces"]:
                vcd = archive.read(path + "/" + trace)
                assert b"$enddefinitions" in vcd and b"\n#" in vcd
        return {"proof": "PASS", "cover": "PASS", "mutant": "FAIL_expected"}
    n = 193 if pr in (194, 195) else 200 if pr >= 200 else pr
    name = named(archive, f"pr{n}-formal/", "/summary.json")
    result = obj(archive, name)
    text = archive.read(name.rsplit("/", 1)[0] + "/yosys.log")
    assert result["status"] == "passed"
    assert (result["good"], result["mutant"], result["select_i"]) == ("unsat", "sat", 1)
    assert result["rtl_sha256"] == sha256(source_bytes(revision, f"tests/fixtures/{FORMAL[pr]}.sv")).hexdigest()
    assert result["log_sha256"] == sha256(text).hexdigest()
    assert re.findall(rb"SAT proof finished - ([^\n]+)", text) == [b"no model found: SUCCESS!", b"model found: FAIL!"]
    assert re.search(rb"(?m)^\s*\\select_i\s+1\s+1\s+1\s*$", text)
    facts = {"proof": "unsat", "mutant": "sat", "witness": 1}
    if pr >= 200:
        facts["pinned_controller_historical"] = pinned
    return facts


def audit_queries(queries, c, report, design):
    expected = (78, 78, 38, 86, 2213, 0, 36, 42) if design == "core" else (0, 0, 0, 0)
    assert queries["catalog_sha256"] == c["detail_sha256"]
    for (q, response), total in zip(queries["responses"], expected, strict=True):
        matched = []
        for r in report["items"]:
            if q.get("target", r["target"]) != r["target"]:
                continue
            if q.get("status", r["semantic_status"]) != r["semantic_status"]:
                continue
            if "guard_status" in q and q["guard_status"] != r.get("guard_evidence", {}).get("status"):
                continue
            if "ast_path" in q and q["ast_path"] not in (r["first_ast_path"], r["second_ast_path"]):
                continue
            matched.append(r)
        start = q.get("offset", 0)
        end = start + q.get("limit", 20)
        assert matched[start:end] == response["items"] and len(matched) == total == response["total"]
        assert response["next_offset"] == (end if end < total else None)
        assert response["schema_version"] == 2 and not response["historical_graph_promoted"]
        assert response["catalog_sha256"] == c["detail_sha256"] and response["input_sha256"] == c["input_sha256"]
        assert response["referenced_detail_sha256"] == {
            **c["semantic_detail_sha256"], **c["guard_detail_sha256"], "178": c["pr178_detail_sha256"],
            "181": c["pr181_detail_sha256"], "187": c["pr187_detail_sha256"]}
    return list(expected)


def audit_member(archive, pr, revision, official):
    from scripts.oracle_writer_decode_pairs_pr191 import projected_dispatch_counts, verify as verify191
    from scripts.oracle_writer_decode_guards_pr192 import PROBES as probes192, verify as verify192
    if pr >= 193:
        from scripts.oracle_writer_decode_initial_pr193 import PROBES as probes193, verify as verify193
    if pr == 194:
        from scripts.oracle_writer_guard_catalog_pr194 import verify as verify194
    elif pr == 195:
        from scripts.oracle_writer_inventory_pr195 import verify as verify195
    elif pr == 196:
        from scripts.oracle_writer_last_decode_pr196 import verify as verify196, verify_rtl_correspondence
    elif pr == 197:
        from scripts.oracle_controller_nba_pr197 import EDGES, EVENT_ORDER, HOLDS, verify as verify197
    elif pr == 198:
        from scripts.oracle_writer_nba_pr198 import EXPECTED, READS, verify as verify198
    elif pr == 200:
        from scripts.oracle_writer_last_flush_pr200 import LINES, expected_matrix, statistics, verify_observations
        from scripts.oracle_non_selection_literal_mux_pr168 import dereference
    elif pr == 201:
        from scripts.oracle_writer_nba_flush_pr201 import EXPECTED, verify as verify201
        from scripts.oracle_writer_last_flush_pr200 import LABELS, STIMULI
    facts = {}
    main = named(archive, f"pr{pr}/", "/summary.json")
    for design in ("core", "alu"):
        c, report = case(archive, pr, design)
        inputs = {}
        for n in STAGES[pr]:
            meta, value = case(archive, n, design)
            assert c["input_sha256"] == meta["input_sha256"]
            if pr == 194 and n >= 190:
                assert c["guard_detail_sha256"][str(n)] == meta["detail_sha256"]
            else:
                assert c[f"pr{n}_detail_sha256"] == meta["detail_sha256"]
            inputs[n] = value
        for key, digest in c["input_sha256"].items():
            raw = archive.read(named(archive, "pr80/", "/" + key, "/" + design + "/"))
            assert sha256(raw).hexdigest() == digest
            if key == "elaborated_ast.json":
                ast = json.loads(raw)
        if pr == 191:
            facts[design] = verify191(design, ast, inputs[178], inputs[190], report)
        elif pr == 192:
            facts[design] = verify192(design, ast, inputs[178], inputs[191], report)
        elif pr == 193:
            facts[design] = verify193(design, ast, inputs[178], inputs[192], report)
        elif pr == 194:
            facts[design] = verify194(design, inputs[190], inputs[192], inputs[193], report)
        elif pr == 195:
            facts[design] = verify195(design, ast, inputs[178], report, official)
        elif pr == 196:
            if design == "core":
                facts[design] = verify196(ast, inputs[178], report)
            else:
                assert not any([inputs[178]["targets"], inputs[194]["items"], inputs[195]["items"], report["items"]])
                facts[design] = {"model_scenarios": 0, "last_writers": 0}
        elif pr == 197:
            facts[design] = verify197(design, ast, report, official)
        elif pr == 198:
            if design == "core":
                sim = obj(archive, main)["simulation"]
                log = archive.read(main.rsplit("/", 1)[0] + "/simulation.log")
                assert sha256(log).hexdigest() == sim["simulation_log_sha256"] and sim["verilator"].startswith("Verilator 5.040 ")
                assert sim["fixture_sha256"] == sha256(source_bytes(revision, "tests/fixtures/writer_case_probe_pr182.sv")).hexdigest()
                assert sim["official_git_blobs"] == {"rtl/include/cv32e40p_pkg.sv": "319e790b62623d5daa0388cc92af1ce83aed61fc",
                                                    "rtl/cv32e40p_controller.sv": "d1c86d6c849e0cc4f41899f0db091866a1ed69ff"}
                samples = []
                model = inputs[196]
                register, = inputs[197]["items"]
                prefix = model["target"].rsplit(".", 1)[0] + "."
                lines = [line.split()[1:] for line in log.decode().splitlines() if line.startswith("WRITER_NBA ")]
                for index, (line, reference) in enumerate(zip(lines, EXPECTED, strict=True)):
                    sample, reset, pre_q, pre_d, post_q, bits = line
                    assert int(sample) == index
                    values = {prefix + signal: int(bit) for signal, bit in zip(READS, bits, strict=True)}
                    samples.append(dict(sample=index, probe=reference[0], reset_n=int(reset), pre_q=int(pre_q),
                                        pre_d=int(pre_d), post_q=int(post_q), readings=values))
                    row = report["items"][index]
                    scenario, = [r for r in model["items"] if r["probe"] == reference[0]]
                    assert register["target"] == model["case_selector"] and register["sampled_source"] == model["target"]
                    if row["status"] == "matched":
                        assert row["modeled_final_writer_ast_path"] == scenario["trace"][-1]["ast_path"]
                        assert row["sample_nba_ast_path"] == register["sample_assignment_ast_path"]
                        assert values == scenario["values"]
                    else:
                        assert [k for k in values if values[k] != scenario["values"][k]] == row["different_signals"]
                assert samples == sim["samples"]
                facts[design] = verify198(ast, report, samples)
            else:
                assert inputs[196]["items"] == inputs[197]["items"] == report["items"] == []
                facts[design] = {"matched": 0, "refused": 0}
        elif pr == 200:
            if design == "core":
                stats = statistics(list(expected_matrix()))
                assert inputs[189]["qualified"] == 16 and report["matrix"] == stats
                assert report["selector_value"] == 9 and report["direct_writer_count"] == 10
                assert report["new_historical_edges"] == 0 and not report["historical_graph_promoted"]
                mapped = {r["ast_path"]: r["source"]["line"]
                          for g in inputs[178]["targets"] for r in g["observed_direct_sites"]}
                scope, = [r for r in inputs[195]["items"] if r["target"] == report["target"]]
                matching_group, = [g for g in scope["case_writers"] if g["selector_values"] == [9]]
                assert set(report["rhs_models"]) == set(scope["unguarded_prefix"] + matching_group["writers"])
                assert sorted(mapped[p] for p in report["rhs_models"]) == list(LINES)
                for p in report["rhs_models"]:
                    assert dereference(ast, p)["source_line_start"] == mapped[p]
                facts[design] = {k: v for k, v in stats.items() if k != "traces"}
            else:
                assert report["matrix"] == {"modeled": 0, "refused": 0, "last_writers": []}
                facts[design] = report["matrix"]
        elif pr == 201:
            if design == "core":
                sim = obj(archive, main)["simulation"]
                log = archive.read(main.rsplit("/", 1)[0] + "/simulation.log")
                assert sha256(log).hexdigest() == sim["simulation_log_sha256"] and sim["verilator"].startswith("Verilator 5.040 ")
                assert sim["fixture_sha256"] == sha256(source_bytes(revision, "tests/fixtures/writer_case_probe_pr182.sv")).hexdigest()
                assert sim["official_git_blobs"] == {"rtl/include/cv32e40p_pkg.sv": "319e790b62623d5daa0388cc92af1ce83aed61fc",
                                                    "rtl/cv32e40p_controller.sv": "d1c86d6c849e0cc4f41899f0db091866a1ed69ff"}
                samples = []
                register, = inputs[197]["items"]
                prefix = register["sampled_source"].rsplit(".", 1)[0] + "."
                sections = re.split(rb"(?m)^FLUSH_NBA_BEGIN (\d+)\n", log)
                assert len(sections) == 1 + 2 * len(EXPECTED)
                for index, (tag, body) in enumerate(zip(sections[1::2], sections[2::2], strict=True)):
                    ingress = [list(map(int, row.split())) for row in re.findall(rb"(?m)^FSM_EDGE ([0-9 ]+)$", body)]
                    observed, = re.findall(rb"(?m)^FLUSH_NBA ([0-9 ]+)$", body)
                    n, reset, q, d, next_q, labels, mask = map(int, observed.split())
                    assert index == n == int(tag)
                    values = {prefix + k: labels >> i & 1 for i, k in enumerate(LABELS)} | {
                        prefix + k: mask >> i & 1 for i, k in enumerate(STIMULI)}
                    samples.append(dict(sample=n, probe=EXPECTED[n][0], reset_n=reset, pre_q=q, pre_d=d, post_q=next_q,
                                        labels=labels, control_mask=mask, ingress=ingress, readings=values))
                    assert report["items"][n]["sample_nba_ast_path"] == register["sample_assignment_ast_path"]
                assert samples == sim["samples"]
                facts[design] = verify201(ast, samples, report, inputs[200])
            else:
                assert not report["items"] and inputs[200]["matrix"]["modeled"] == 0
                facts[design] = {"matched": 0, "last_writers": []}
        assert all(c[k] == v for k, v in facts[design].items())
        if pr == 194:
            q = obj(archive, named(archive, "pr194/", "/query-results.json"))
            assert q["status"] == "passed" and q["queries"] == 12
            facts[design]["queries"] = audit_queries(q["cases"][design], c, report, design)
    if pr == 196:
        ref = obj(archive, main)["rtl_correspondence"]
        rows = {}
        for n, label, expected in ((192, b"DECODE_GUARD", probes192), (193, b"DECODE_INITIAL", probes193)):
            path = named(archive, f"pr{n}/", "/summary.json")
            original = archive.read(path)
            log = archive.read(path.rsplit("/", 1)[0] + "/simulation.log")
            provenance = {"summary_sha256": sha256(original).hexdigest(), "log_sha256": sha256(log).hexdigest()}
            assert ref["source_observations"][str(n)] == provenance
            rows[n] = [tuple(map(int, row.split())) for row in re.findall(rb"(?m)^" + label + rb" ([0-9 ]+)$", log)]
            assert tuple(rows[n]) == expected
            assert rows[n] == [tuple(r) for r in json.loads(original)["simulation"]["readings"]]
        assert ref["scope"] == "comparison_of_previous_final_values_only"
        assert ref["comparisons"] == verify_rtl_correspondence(rows)
        facts["compared_final_values"] = len(ref["comparisons"])
    if pr == 200:
        ref = obj(archive, main)["rtl_correspondence"]
        path = named(archive, "pr189/", "/summary.json")
        original = archive.read(path)
        log = archive.read(path.rsplit("/", 1)[0] + "/simulation.log")
        rows = [list(map(int, row.split())) for row in re.findall(rb"(?m)^FLUSH_WB ([0-9 ]+)$", log)]
        assert sha256(original).hexdigest() == ref["summary_sha256"]
        assert sha256(log).hexdigest() == ref["log_sha256"] == json.loads(original)["simulation"]["simulation_log_sha256"]
        assert rows == json.loads(original)["simulation"]["readings"]
        assert verify_observations(rows) == {k: ref[k] for k in ("stimuli", "scope")}
        facts["compared_final_values"] = ref["stimuli"]
    if pr in (191, 192, 193, 197):
        log = archive.read(main.rsplit("/", 1)[0] + "/simulation.log")
        sim = obj(archive, main)["simulation"]
        assert sha256(log).hexdigest() == sim["simulation_log_sha256"] and sim["verilator"].startswith("Verilator 5.040 ")
        if pr == 197:
            samples = re.findall(rb"(?m)^FSM_(EDGE|HOLD) (\d+ \d+ \d+ \d+)$", log)
            assert tuple(k.decode() for k, _ in samples) == EVENT_ORDER
            for kind, expected, field, count in ((b"EDGE", EDGES, "edges", "clock_edges"),
                                                (b"HOLD", HOLDS, "holds", "edge_free_observations")):
                rows = [list(map(int, v.split())) for k, v in samples if k == kind]
                assert rows == sim[field] == [list(v) for v in expected] and len(rows) == sim[count]
                facts[count] = len(rows)
            assert sim["fixture_sha256"] == sha256(source_bytes(revision, "tests/fixtures/writer_case_probe_pr182.sv")).hexdigest()
            assert sim["official_git_blobs"] == {"rtl/include/cv32e40p_pkg.sv": "319e790b62623d5daa0388cc92af1ce83aed61fc",
                                                "rtl/cv32e40p_controller.sv": "d1c86d6c849e0cc4f41899f0db091866a1ed69ff"}
            return facts
        tag = {191: b"COUNTS", 192: b"DECODE_GUARD", 193: b"DECODE_INITIAL"}[pr]
        readings = [tuple(map(int, row.split())) for row in re.findall(rb"(?m)^" + tag + rb" ([0-9 ]+)$", log)]
        if pr == 191:
            expected = projected_dispatch_counts()
            assert readings == [(i,j,expected[-2 if i==9 else i-1,j-1]) for i in range(10) for j in range(5)]
            assert sim["admissible_valuations"] == 429 and sim["stimuli"] == 8192
            assert sim["arm_counts"] == [list(v) for v in readings]
        else:
            assert tuple(readings) == (probes192 if pr == 192 else probes193)
            assert sim["stimuli"] == sim["next_state_checks"] == 12
            assert sim["readings"] == [list(v) for v in readings]
            exact_fixture = subprocess.check_output(
                ["git", "show", revision + ":tests/fixtures/writer_case_probe_pr182.sv"], cwd=ROOT)
            assert sim["fixture_sha256"] == sha256(exact_fixture).hexdigest()
            assert sim["official_git_blobs"] == {"rtl/include/cv32e40p_pkg.sv": "319e790b62623d5daa0388cc92af1ce83aed61fc",
                                                "rtl/cv32e40p_controller.sv": "d1c86d6c849e0cc4f41899f0db091866a1ed69ff"}
        facts["stimuli"] = sim["stimuli"]
    return facts


def audit_cpu(archive, pr, revision, official):
    from scripts.cv32e40p_pr63 import COMMIT, EXTRA_BLOBS, blob_bytes
    from scripts.cv32e40p_pr65 import CLOCK_GATE, CONFIG, CORE_PINS, MANIFEST, check_manifest
    from scripts.oracle_core_boot_pr203 import NOP, PROGRAMS, verify_transcript
    from scripts.rtl_fixtures import load_lock
    facts = {}
    parent_data = None
    for n in (203, 204, 205, 207, 208, 210, 211, 212, 213, 215, 218, 219, 221, 222, 224, 225, 226, 227, 229, 231, 232, 234, 238, 240, 242):
        if n > pr:
            break
        name = named(archive, f"pr{n}/", "/summary.json")
        directory = name.rsplit("/", 1)[0]
        raw = archive.read(name)
        result = json.loads(raw)
        assert result["status"] == "passed" and result["retirement_trace"] == "not_observed"
        assert result["formal_proof"] == "not_performed"
        if n == 203:
            fixture = source_bytes(revision, "tests/fixtures/cv32e40p_core_boot_pr203.sv")
            assert result["fixture_sha256"] == sha256(fixture).hexdigest()
            entry, = [e for e in load_lock() if e["repository"] == "openhwfoundation/cv32e40p"]
            assert result["upstream_commit"] == COMMIT == entry["commit"] and result["configuration"] == CONFIG
            assert result["clock_gate_simulation_model"] == CLOCK_GATE and result["verilator"].startswith("Verilator 5.040 ")
            manifest = (official / MANIFEST).read_text()
            assert result["source_compile_order"] == check_manifest(manifest)
            assert result["official_git_blobs"] == {**entry["blobs"], **EXTRA_BLOBS, **CORE_PINS}
            for path, digest in result["official_git_blobs"].items():
                assert blob_bytes((official / path).read_bytes()) == digest
            build = archive.read(directory + "/build.log")
            assert result["build_log_sha256"] == sha256(build).hexdigest()
            from collections import Counter
            warnings = Counter(x.decode() for x in re.findall(rb"(?m)^%Warning-([A-Z0-9_]+):", build))
            assert warnings == result["warning_categories"] and not warnings["PINMISSING"]
            parent_data = sha256(raw).hexdigest(), result.get("model_sha256")
            programs = PROGRAMS
        elif n == 204:
            from scripts.oracle_core_memory_pr204 import PROGRAMS as memory, interpret
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            programs = memory
        elif n == 205:
            from scripts.oracle_core_lanes_pr205 import PROGRAMS as lanes, interpret
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            programs = lanes
        elif n == 207:
            from scripts.oracle_core_trap_pr207 import PROGRAMS as traps, ROM_WORDS, verify
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == "bounded_whole_core_m_mode_ecall_and_mret"
            programs = traps
        elif n == 208:
            from scripts.oracle_core_irq_pr208 import PROGRAMS as interrupts, verify as verify_irq
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == "bounded_whole_core_machine_external_irq"
            programs = interrupts
        elif n == 210:
            from scripts.oracle_core_wfi_pr210 import PROGRAMS as sleep, verify as verify_wfi
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == "bounded_whole_core_wfi_local_wake"
            programs = sleep
        elif n == 211:
            from scripts.oracle_core_wfi_trap_pr211 import PROGRAMS as waking, verify as verify_wfi_trap
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == "bounded_whole_core_wfi_wake_trap_return"
            programs = waking
        elif n == 212:
            from scripts.oracle_core_id_events_pr212 import PROGRAMS as events, verify as verify_id_events
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == "bounded_whole_core_id_performance_event_sampling"
            programs = events
        elif n == 213:
            from scripts.oracle_core_minstret_pr213 import PROGRAMS as counter, verify as verify_counter
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == "bounded_whole_core_minstret_count_and_inhibit"
            programs = counter
        elif n == 215:
            from scripts.oracle_core_division_pr215 import PROGRAMS as division, verify as verify_division
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == "bounded_whole_core_multicycle_div_rem"
            programs = division
        elif n == 242:
            from scripts.oracle_core_counter_memory_pr242 import PROGRAMS as counter_memory, SCOPE, verify as verify_counter_memory
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == SCOPE
            programs = counter_memory
        elif n == 240:
            from scripts.oracle_core_illegal_pr240 import PROGRAMS as illegal, SCOPE, verify as verify_illegal
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == SCOPE
            programs = illegal
        elif n == 238:
            from scripts.oracle_core_split_store_pr238 import PROGRAMS as visible_store, SCOPE, verify as verify_store
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == SCOPE
            programs = visible_store
        elif n == 234:
            from scripts.oracle_core_split_latency_pr234 import PROGRAMS as latency, SCOPE, verify as verify_latency
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == SCOPE
            programs = latency
        elif n == 232:
            from scripts.oracle_core_split_half_pr232 import PROGRAMS as half, SCOPE, verify as verify_half
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == SCOPE
            programs = half
        elif n == 231:
            from scripts.oracle_core_split_word_pr231 import PROGRAMS as split, SCOPE, verify as verify_split
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == SCOPE
            programs = split
        elif n == 229:
            from scripts.oracle_core_memory_provenance_pr229 import PROGRAMS as memory_provenance, SCOPE, verify as verify_provenance
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == SCOPE
            programs = memory_provenance
        elif n == 227:
            from scripts.oracle_core_branch_store_pr227 import PROGRAMS as branch_store, SCOPE, verify as verify_branch_store
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == SCOPE
            programs = branch_store
        elif n == 226:
            from scripts.oracle_core_branch_load_pr226 import PROGRAMS as branch_load, SCOPE, verify as verify_branch_load
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == SCOPE
            programs = branch_load
        elif n == 225:
            from scripts.oracle_core_load_register_pr225 import PROGRAMS as load_register, SCOPE, verify as verify_load_register
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == SCOPE
            programs = load_register
        elif n == 224:
            from scripts.oracle_core_load_waw_pr224 import PROGRAMS as waw, SCOPE, verify as verify_waw
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == SCOPE
            programs = waw
        elif n == 222:
            from scripts.oracle_core_load_consumer_pr222 import PROGRAMS as loads, SCOPE, verify as verify_load
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == SCOPE
            programs = loads
        elif n == 221:
            from scripts.oracle_core_divider_consumer_pr221 import PROGRAMS as consumers, SCOPE, verify as verify_consumer
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == SCOPE
            programs = consumers
        elif n == 219:
            from scripts.oracle_core_divider_backpressure_pr218 import PROGRAMS as backpressure
            from scripts.oracle_core_divider_register_pr219 import SCOPE, verify as verify_register
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == SCOPE
            programs = backpressure
        elif n == 218:
            from scripts.oracle_core_divider_backpressure_pr218 import PROGRAMS as backpressure, verify as verify_backpressure
            assert (result["pr203_summary_sha256"], result["model_sha256"]) == parent_data
            assert result["scope"] == "bounded_whole_core_obi_divider_backpressure"
            programs = backpressure
        assert result["cases"].keys() == {f"{p}-{mode}" for p in programs for mode in ("direct", "stalled")}
        campaign_facts = facts.setdefault(str(n), {})
        for tag, case in result["cases"].items():
            program, mode = tag.rsplit("-", 1)
            padded = archive.read(directory + "/" + case["program"])
            transcript = archive.read(directory + "/" + case["transcript"])
            assert case["program_sha256"] == sha256(padded).hexdigest()
            assert case["transcript_sha256"] == sha256(transcript).hexdigest()
            words = programs[program]
            rom_words = ROM_WORDS if n in (207, 208, 211, 240) or (n == 212 and len(words) > 64) else 64
            assert [int(line, 16) for line in padded.splitlines()] == [*words, *([NOP] * (rom_words - len(words)))]
            extra = {}
            if n == 204:
                transactions, branches = interpret(words)
                assert case["reference_branches"] == branches
                extra["data_transactions"] = transactions
            elif n == 205:
                extra["data_transactions"] = interpret(words)
            if n == 242:
                evidence = verify_counter_memory(transcript.decode(), program, words, mode == "stalled")
                t = evidence["target_timeline"]
                assert t["counter_edge"] + int(mode == "stalled") == evidence["split_accesses"][0]["beats"][0]["grant_cycle"]
                assert t["counter_edge"] < t["first_response"] < t["final_response"]
                assert t["delta"] == int("_enabled_" in program)
            elif n == 240:
                evidence = verify_illegal(transcript.decode(), program, words, mode == "stalled")
                trap = evidence["trap_observation"]
                assert bool(trap) == program.startswith("illegal_trap_")
                if trap:
                    assert evidence["store_signature"][1:3] == [[0x50, 2, 15], [0x54, 0x118, 15]]
                else:
                    assert evidence["store_signature"][1] == [0x48, 19, 15]
                assert evidence["store_signature"][-1] == [0x44, 26, 15]
            elif n == 238:
                evidence = verify_store(transcript.decode(), program, words, mode == "stalled")
                offset = int(program[-1])
                split = (offset != 0 if "_word_" in program else offset == 3)
                assert evidence["intermediate_fronts"] == (8 if split else 0)
                assert (evidence["intermediate"] is not None) == split
                access, = evidence["split_accesses"]
                assert access["pc"] == 0x118 and len(access["beats"]) == 1 + int(split)
            elif n == 234:
                evidence = verify_latency(transcript.decode(), program, words, mode == "stalled")
                pair = [8, 1] if program.endswith("_first") else [1, 8]
                expected = [0x12345678] if "_word_" in program else [0xFFFF80E5, 0x80E5]
                assert [r["final_wb_data"] for r in evidence["load_assembly_records"]] == expected
                assert all([b["response_cycle"] - b["grant_cycle"] for b in a["beats"]] == pair
                           for a in evidence["split_accesses"][1:])
            elif n == 232:
                evidence = verify_half(transcript.decode(), program, words, mode == "stalled")
                offset = int(program[-1])
                masks = [8, 1] if offset == 3 else [3 << offset]
                expected = [0xFFFF80E5, 0x80E5] if "_negative_" in program else [0x4FE5, 0x4FE5]
                assert [a["pc"] for a in evidence["split_accesses"]] == [0x118, 0x11C, 0x120]
                assert [[b["lanes"] for b in a["beats"]] for a in evidence["split_accesses"]] == [masks] * 3
                assert [r[1] for r in evidence["store_signature"][-4:-2]] == expected
            elif n == 231:
                evidence = verify_split(transcript.decode(), program, words, mode == "stalled")
                offset = int(program[-1])
                masks = ([15 ^ ((1 << offset) - 1), (1 << offset) - 1] if offset else [15])
                assert [a["pc"] for a in evidence["split_accesses"]] == [0x118, 0x11C]
                assert [[b["lanes"] for b in a["beats"]] for a in evidence["split_accesses"]] == [masks, masks]
                assert evidence["store_signature"][-3] == [0x50, 0x12345678, 15]
            elif n == 229:
                evidence = verify_provenance(transcript.decode(), program, words, mode == "stalled")
                previous = facts["227" if program.startswith("branch_store_") else "226"][tag]
                assert all(evidence[key] == value for key, value in previous.items())
                pcs = [0x10C, 0x110, 0x120]
                if tag.startswith("branch_store_fallthrough_"):
                    pcs.insert(2, 0x118)
                assert [row["pc"] for row in evidence["memory_records"]] == pcs
            elif n == 227:
                evidence = verify_branch_store(transcript.decode(), program, words, mode == "stalled")
                taken = "_taken_" in tag
                requests = evidence["side_store_requests"]
                assert sum(r[0] == "CPU_STORE" for r in requests) == int(not taken)
                assert (evidence["side_store_response"] is None) == taken
                assert all(r[2:] == [0x48, 19, 15] for r in requests)
                assert evidence["store_signature"][-1] == [0x44, 26, 15]
            elif n == 226:
                evidence = verify_branch_load(transcript.decode(), program, words, mode == "stalled")
                taken = "_taken_" in tag
                assert len(evidence["fallthrough_admissions"]) == int(not taken)
                assert evidence["store_signature"][-1] == [0x44, 26 if taken else 14, 15]
                earlier = "-direct" in tag and "_delayed-" in tag
                if earlier and taken:
                    assert evidence["load_response_cycle"] - (evidence["branch_id_cycle"] + 1) == 31
            elif n == 225:
                evidence = verify_load_register(transcript.decode(), program, words, mode == "stalled")
                previous = facts["224"][tag]
                assert all(evidence[k] == v for k, v in previous.items())
                a = evidence["port_a_x3_writes"]
                assert len(a) == (32 if "_delayed-" in tag else 1)
                assert a[-1][1] == 19 and all(row[1] == row[3] == 0 for row in a[:-1])
            elif n == 224:
                evidence = verify_waw(transcript.decode(), program, words, mode == "stalled")
                writer_counts = {"load_waw_same_next-direct": 1, "load_waw_same_delayed-direct": 32}
                assert evidence["writer_hazard_edges"] == writer_counts.get(tag, 0)
                assert evidence["consumer_hazard_edges"] == (31 if tag == "load_waw_other_delayed-direct" else 0)
                assert evidence["store_signature"][-1] == [0x44, 14 if "_same_" in tag else 26, 15]
            elif n == 222:
                evidence = verify_load(transcript.decode(), program, words, mode == "stalled")
                wb_cases = {"load_consumer_immediate_next-direct", "load_consumer_immediate_delayed-direct",
                            "load_consumer_immediate_delayed-stalled"}
                assert evidence["consumer_selector"] == (2 if tag in wb_cases else 0)
                assert evidence["consumer_raw_a"] == (3 if tag in wb_cases else 19)
                assert evidence["consumer_operand_a"] == 19
            elif n == 221:
                evidence = verify_consumer(transcript.decode(), program, words, mode == "stalled")
                direct_ex = {"divider_consumer_immediate_next-direct", "divider_consumer_immediate_delayed-direct",
                             "divider_consumer_immediate_delayed-stalled"}
                older_raw = direct_ex - {"divider_consumer_immediate_delayed-direct"}
                assert evidence["consumer_selector"] == (1 if tag in direct_ex else 0)
                assert evidence["consumer_raw_a"] == (3 if tag in older_raw else 6)
                assert evidence["consumer_operand_a"] == 6
            elif n == 219:
                evidence = verify_register(transcript.decode(), program, words, mode == "stalled")
                previous = facts["218"][tag]
                assert all(evidence[k] == v for k, v in previous.items())
                rows = evidence["register_samples"]
                transfer = previous["divider_packet"]["transfer_cycle"]
                before_transfer = [row for row in rows if row[0] < transfer and row[4:6] == [1, 3]]
                assert len(before_transfer) == (63 if tag == "divider_response_delayed-direct" else 32)
                assert {row[-1] for row in before_transfer} >= {0, 1, 3}
                assert sum(row[-1] == 6 for row in before_transfer) == (31 if len(before_transfer) == 63 else 0)
            elif n == 218:
                evidence = verify_backpressure(transcript.decode(), program, words, mode == "stalled")
            elif n == 215:
                evidence = verify_division(transcript.decode(), program, words, mode == "stalled")
            elif n == 213:
                evidence = verify_counter(transcript.decode(), program, words, mode == "stalled")
            elif n == 212:
                evidence = verify_id_events(transcript.decode(), program, words, mode == "stalled")
            elif n == 211:
                evidence = verify_wfi_trap(transcript.decode(), words, mode == "stalled",
                                           program == "wfi_trap_global_mask")
            elif n == 210:
                evidence = verify_wfi(transcript.decode(), words, mode == "stalled", program == "wfi_local_masked")
            elif n == 208:
                evidence = verify_irq(transcript.decode(), words, mode == "stalled", program == "irq_globally_masked")
            elif n == 207:
                evidence = verify(transcript.decode(), words, mode == "stalled")
            else:
                evidence = verify_transcript(transcript.decode(), words, mode == "stalled", **extra)
            assert all(case[k] == v for k, v in evidence.items())
            campaign_facts[tag] = evidence
    return facts


def audit_external_isa(archive, revision, *, division=False):
    from scripts.oracle_external_isa_pr214 import reconcile
    from scripts.run_external_isa_pr214 import CAMPAIGNS, COMMIT, SOURCES

    name = named(archive, "pr215-isa/" if division else "pr214/", "/summary.json")
    root = name.rsplit("/", 1)[0]
    result = obj(archive, name)
    assert result["status"] == "passed" and result["external_commit"] == COMMIT
    assert result["external_source_sha256"] == SOURCES
    assert result["scope"] == "external_rv32_reference_for_directed_core_images"
    assert result["retirement_trace"] == "not_observed_in_rtl" and result["formal_proof"] == "not_performed"
    adapter = source_bytes(revision, "tests/fixtures/mini_rv32_reference_pr214.c")
    assert result["adapter_sha256"] == sha256(adapter).hexdigest()
    assert result["build_log_sha256"] == sha256(archive.read(root + "/build.log")).hexdigest()
    for path, digest in SOURCES.items():
        assert sha256(archive.read(root + "/" + Path(path).name)).hexdigest() == digest
    reports = {}
    campaigns = (215,) if division else CAMPAIGNS
    for n in campaigns:
        path = named(archive, f"pr{n}/", "/summary.json")
        raw = archive.read(path)
        assert sha256(raw).hexdigest() == result["parents"][str(n)]
        reports[n] = (path.rsplit("/", 1)[0], json.loads(raw)["cases"])
    expected_cases = {(n, name.rsplit("-", 1)[0]) for n in campaigns if n != 212 for name in reports[n][1]}
    assert expected_cases == {(r["rtl_stage"], name) for name, r in result["cases"].items()}
    facts = {}
    for name, case in result["cases"].items():
        n = case["rtl_stage"]
        path, cases = reports[n]
        tags = [f"{name}-direct", f"{name}-stalled"]
        rtl = [cases[tag] for tag in tags]
        program = archive.read(path + "/" + rtl[0]["program"])
        assert sha256(program).hexdigest() == case["program_sha256"]
        assert all(r["program_sha256"] == case["program_sha256"] for r in rtl)
        ids = [reports[212][1][tag] for tag in tags] if n in (204, 207) else []
        assert all(r["program_sha256"] == case["program_sha256"] for r in ids)
        trace = archive.read(root + "/" + case["trace"])
        assert sha256(trace).hexdigest() == case["trace_sha256"]
        words = [int(line, 16) for line in program.splitlines()]
        facts[name] = reconcile(trace.decode(), words, rtl, ids)
        assert all(case[k] == v for k, v in facts[name].items())
    return facts


def audit_pipeline_isa(archive, revision):
    from scripts.oracle_external_isa_pr228 import CAMPAIGNS, SCOPE, images, verify
    from scripts.run_external_isa_pr214 import COMMIT, SOURCES

    summary = named(archive, "pr228/", "/summary.json")
    root = summary.rsplit("/", 1)[0]
    result = obj(archive, summary)
    assert result["status"] == "passed" and result["external_commit"] == COMMIT
    assert result["external_source_sha256"] == SOURCES and result["scope"] == SCOPE
    assert result["retirement_trace"] == "not_observed_in_rtl" and result["formal_proof"] == "not_performed"
    assert result["adapter_sha256"] == sha256(source_bytes(revision, "tests/fixtures/mini_rv32_reference_pr214.c")).hexdigest()
    assert result["build_log_sha256"] == sha256(archive.read(root + "/build.log")).hexdigest()
    for path, digest in SOURCES.items():
        assert sha256(archive.read(root + "/" + Path(path).name)).hexdigest() == digest
    reports, directories = {}, {}
    assert result["parents"].keys() == {str(n) for n in CAMPAIGNS}
    for n in CAMPAIGNS:
        name = named(archive, f"pr{n}/", "/summary.json")
        raw = archive.read(name)
        assert result["parents"][str(n)] == sha256(raw).hexdigest()
        reports[n], directories[n] = json.loads(raw), name.rsplit("/", 1)[0]
    groups = images(reports, lambda n, image: archive.read(directories[n] + "/" + image))
    assert result["cases"].keys() == groups.keys() and len(groups) == 11
    facts = {}
    for digest, group in groups.items():
        case = result["cases"][digest]
        assert group["image"] == archive.read(root + "/" + digest + ".hex")
        log = archive.read(root + "/" + case["trace"])
        assert case["trace_sha256"] == sha256(log).hexdigest()
        facts[digest] = verify(log.decode(), group)
        assert all(case[key] == value for key, value in facts[digest].items())
    return facts


def audit_memory_isa(archive):
    from scripts.oracle_memory_isa_pr230 import SCOPE, verify

    result = obj(archive, named(archive, "pr230/", "/summary.json"))
    assert result["status"] == "passed" and result["scope"] == SCOPE
    assert result["retirement_trace"] == "not_observed_in_rtl" and result["formal_proof"] == "not_performed"
    parents = {}
    assert result["parents"].keys() == {"228", "229"}
    for number in (228, 229):
        name = named(archive, f"pr{number}/", "/summary.json")
        raw = archive.read(name)
        assert sha256(raw).hexdigest() == result["parents"][str(number)]
        parents[number] = name.rsplit("/", 1)[0], json.loads(raw)["cases"]
    isa_directory, isa = parents[228]
    rtl_directory, rtl = parents[229]
    assert result["cases"].keys() == rtl.keys() and len(rtl) == 16
    facts = {}
    for tag, case in rtl.items():
        digest = case["program_sha256"]
        ref = isa[digest]
        parent = 227 if tag.startswith("branch_store_") else 226
        assert [parent, tag] in ref["rtl_references"]
        program = archive.read(rtl_directory + "/" + case["program"])
        trace = archive.read(isa_directory + "/" + ref["trace"])
        assert sha256(program).hexdigest() == digest and sha256(trace).hexdigest() == ref["trace_sha256"]
        effects = verify(trace.decode(), [int(line, 16) for line in program.splitlines()], case["memory_records"])
        assert result["cases"][tag] == {"program_sha256": digest, "trace_sha256": ref["trace_sha256"], "effects": effects}
        facts[tag] = effects
    assert sum(map(len, facts.values())) == 52
    return facts


def audit_illegal_isa(archive, revision):
    from scripts.oracle_illegal_isa_pr241 import SCOPE, verify
    from scripts.run_external_isa_pr214 import COMMIT, SOURCES

    summary = named(archive, "pr241/", "/summary.json")
    root = summary.rsplit("/", 1)[0]
    result = obj(archive, summary)
    assert result["status"] == "passed" and result["scope"] == SCOPE
    assert result["external_commit"] == COMMIT and result["external_source_sha256"] == SOURCES
    assert result["retirement_trace"] == "not_observed_in_rtl" and result["formal_proof"] == "not_performed"
    assert result["adapter_sha256"] == sha256(source_bytes(revision, "tests/fixtures/mini_rv32_reference_pr214.c")).hexdigest()
    assert result["build_log_sha256"] == sha256(archive.read(root + "/build.log")).hexdigest()
    for path, digest in SOURCES.items():
        assert sha256(archive.read(root + "/" + Path(path).name)).hexdigest() == digest
    parent = named(archive, "pr240/", "/summary.json")
    directory = parent.rsplit("/", 1)[0]
    raw = archive.read(parent)
    assert sha256(raw).hexdigest() == result["parent_sha256"]
    cases = json.loads(raw)["cases"]
    assert cases.keys() == result["cases"].keys() and len(cases) == 8
    facts = {}
    for name, case in cases.items():
        proof = result["cases"][name]
        program = archive.read(directory + "/" + case["program"])
        digest = sha256(program).hexdigest()
        assert case["program_sha256"] == proof["program_sha256"] == digest and proof["trace"] == digest + ".log"
        trace = archive.read(root + "/" + proof["trace"])
        assert sha256(trace).hexdigest() == proof["trace_sha256"]
        facts[name] = verify(trace.decode(), [int(line, 16) for line in program.splitlines()], case)
        assert all(proof[k] == value for k, value in facts[name].items())
    assert len({c["trace"] for c in result["cases"].values()}) == 2
    assert sum(len(c["memory_effects"]) for c in facts.values()) == 36
    assert sum(len(c["exceptions"]) for c in facts.values()) == 4
    return facts


def audit_rvfi_compatibility(archive):
    from scripts.cv32e40p_pr63 import COMMIT, blob_bytes
    from scripts.oracle_rvfi_compatibility_pr243 import build_status, inventory, lint_warnings
    from scripts.run_rvfi_compatibility_pr243 import EXTRAS, INTERFACE, SCOPE, WRAPPER

    summary = named(archive, "pr243/", "/summary.json")
    root = summary.rsplit("/", 1)[0]
    result = obj(archive, summary)
    assert result["status"] == "passed" and result["scope"] == SCOPE
    assert result["upstream_commit"] == COMMIT and result["extra_git_blobs"] == EXTRAS
    assert result["trace_status"] == "not_executed" and result["verilator"].startswith("Verilator 5.040 ")
    raw = {name: archive.read(root + "/official_sources/" + name) for name in EXTRAS}
    assert {name: blob_bytes(data) for name, data in raw.items()} == EXTRAS
    ports = inventory(raw[INTERFACE].decode(), raw[WRAPPER].decode())
    assert (ports["input_count"], ports["output_count"], len(ports["bindings"])) == (232, 281, 159)
    assert len(ports["unbound_inputs"]) == 73 and ports == result["inventory"]
    logs = {name: archive.read(root + "/" + name) for name in ("lint.log", "build.log")}
    assert result["logs"] == {name: sha256(log).hexdigest() for name, log in logs.items()}
    assert lint_warnings(logs["lint.log"].decode(), ports) == result["missing_pin_warnings"] == 354
    assert build_status(logs["build.log"].decode(), result["build_returncode"]) == result["build_status"]
    return {"unbound_inputs": ports["unbound_inputs"], "build_status": result["build_status"]}


def audit_rvfi_observations(archive, revision):
    from scripts.cv32e40p_pr63 import COMMIT, blob_bytes
    from scripts.oracle_core_illegal_pr240 import PROGRAMS
    from scripts.oracle_rvfi_observations_pr244 import SCOPE, bench_source, unbound_reads, verify
    from scripts.run_rvfi_compatibility_pr243 import EXTRAS, INTERFACE, WRAPPER
    from scripts.run_rvfi_observations_pr244 import FLAGS

    summary = named(archive, "pr244/", "/summary.json")
    root = summary.rsplit("/", 1)[0]
    result = obj(archive, summary)
    assert result["status"] == "passed" and result["scope"] == SCOPE
    assert result["upstream_commit"] == COMMIT and result["extra_git_blobs"] == EXTRAS
    assert result["retirement_trace"] == "not_established" and result["flags"] == FLAGS
    raw = {name: archive.read(root + "/official_sources/" + name) for name in EXTRAS}
    assert {name: blob_bytes(data) for name, data in raw.items()} == EXTRAS
    assert result["unbound_inputs_referenced_in_body"] == unbound_reads(raw[INTERFACE].decode(), raw[WRAPPER].decode()) == []
    fixture = source_bytes(revision, "tests/fixtures/cv32e40p_core_boot_pr203.sv")
    monitor = source_bytes(revision, "tests/fixtures/rvfi_observer_pr244.svh")
    assert (result["fixture_sha256"], result["monitor_sha256"]) == (sha256(fixture).hexdigest(), sha256(monitor).hexdigest())
    bench = archive.read(root + "/bench.sv")
    assert result["bench_sha256"] == sha256(bench).hexdigest() and bench == bench_source(fixture.decode(), monitor.decode()).encode()
    assert result["build_log_sha256"] == sha256(archive.read(root + "/build.log")).hexdigest()
    assert result["verilator"].startswith("Verilator 5.040 ")
    parents = {}
    for number in (240, 241):
        name = named(archive, f"pr{number}/", "/summary.json")
        raw = archive.read(name)
        assert result["parents"][str(number)] == sha256(raw).hexdigest()
        parents[number] = json.loads(raw)["cases"]
    assert result["cases"].keys() == parents[240].keys() == parents[241].keys() and len(result["cases"]) == 8
    facts = {}
    for tag, case in result["cases"].items():
        log = archive.read(root + "/" + tag + ".log")
        assert sha256(log).hexdigest() == case["trace_sha256"]
        name, mode = tag.rsplit("-", 1)
        facts[tag] = verify(log.decode(), name, PROGRAMS[name], mode == "stalled", parents[241][tag])
        assert all(case[k] == v for k, v in facts[tag].items())
        assert all(parents[240][tag][k] == v for k, v in facts[tag]["verified_rtl"].items())
    assert sum(len(c["memory_field_observations"]) for c in facts.values()) == 36
    assert all(r["memory_data"] == [0, 0] for c in facts.values() for r in c["memory_field_observations"])
    return facts


def main():
    if not __debug__:
        raise RuntimeError("Archive audit requires active assertions")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pr", type=int, choices=range(191, 245))
    p.add_argument("head")
    p.add_argument("member", type=Path)
    p.add_argument("member_digest")
    p.add_argument("formal", type=Path)
    p.add_argument("formal_digest")
    p.add_argument("--official-source-root", type=Path)
    a = p.parse_args()
    if re.fullmatch(r"[a-f0-9]{40}", a.head) is None:
        p.error("head must be a full Git commit SHA")
    if a.pr >= 195 and a.official_source_root is None:
        p.error("--official-source-root is required for PR195 and later")
    facts = {}
    for kind, blob, digest in (("member", a.member, a.member_digest), ("formal", a.formal, a.formal_digest)):
        assert file_sha(blob) == digest.removeprefix("sha256:")
        with ZipFile(blob) as z:
            assert len(z.namelist()) == len(set(z.namelist())) and z.testzip() is None
            if kind == "formal":
                facts[kind] = audit_formal(z, a.pr, a.head, a.official_source_root)
            else:
                facts[kind] = audit_member(z, 198 if a.pr == 199 else min(a.pr, 201), a.head, a.official_source_root)
                if a.pr >= 203:
                    facts["cpu"] = audit_cpu(z, a.pr, a.head, a.official_source_root)
                if a.pr >= 214:
                    facts["external_isa"] = audit_external_isa(z, a.head)
                if a.pr >= 215:
                    facts["division_isa"] = audit_external_isa(z, a.head, division=True)
                if a.pr >= 217:
                    facts["divider"] = audit_divider(z, a.head, a.official_source_root, formal=False)
                if a.pr >= 220:
                    facts["register_file"] = audit_register_file(z, a.head, a.official_source_root, formal=False)
                if a.pr >= 223:
                    facts["forwarding"] = audit_forwarding_priority(z, a.head, a.official_source_root, formal=False)
                if a.pr >= 228:
                    facts["pipeline_isa"] = audit_pipeline_isa(z, a.head)
                if a.pr >= 230:
                    facts["memory_isa"] = audit_memory_isa(z)
                if a.pr >= 241:
                    facts["illegal_isa"] = audit_illegal_isa(z, a.head)
                if a.pr >= 243:
                    facts["rvfi_compatibility"] = audit_rvfi_compatibility(z)
                if a.pr >= 244:
                    facts["rvfi_observations"] = audit_rvfi_observations(z, a.head)
    print(json.dumps(facts))


if __name__ == "__main__":
    main()
