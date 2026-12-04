"""Reconcile explicit pin bindings and read raw SBY witness transitions."""
import re

TOP = "controller_nba_properties_pr199"


def verify_profile(controller, wrapper):
    source = re.sub(r"//[^\n]*", "", controller)
    declared = re.findall(r"(?m)^\s*input\s+\w+\s*(?:\[[^\]]+\]\s*)*(\w+)\s*,?", source)
    actual = re.findall(r"\.(\w+)\(([^()]*)\)", wrapper)
    profile = dict(actual)
    assert len(set(declared)) == len(declared) == 64 and len(profile) == len(actual)
    signals = {
        "clk": "clk", "clk_ungated_i": "clk", "rst_n": "rst_n", "fetch_enable_i": "fetch",
        "instr_valid_i": "instruction_valid", "id_ready_i": "ready", "fencei_insn_i": "fence",
        "debug_single_step_i": "step", "data_err_i": "data_error", "is_fetch_failed_i": "fetch_error",
        "ecall_insn_i": "ecall", "irq_req_ctrl_i": "irq", "debug_req_i": "debug_req",
    }
    parameters = {"COREV_CLUSTER": "0", "COREV_PULP": "0", "FPU": "0"}
    assert profile.keys() == set(declared) | parameters.keys()
    assert all(profile[k] == v for k, v in (signals | parameters).items())
    assert profile["current_priv_lvl_i"] == "cv32e40p_pkg::PRIV_LVL_U"
    assert all(re.fullmatch(r"\d+'b0", profile[k]) for k in set(declared) - signals.keys() - {"current_priv_lvl_i"})
    assert re.findall(r"assign (\w+)\s*=\s*dut\.(\w+);", wrapper) == [("d", "ctrl_fsm_ns"), ("q", "ctrl_fsm_cs")]
    return {"symbolic_pins": len(signals), "tied_inputs": len(declared) - len(signals)}


def witness_values(text, scope, names):
    """Read solver steps, excluding VCD timestamps that only toggle smt_clock."""
    hierarchy, ids, samples, state = [], {}, [], {}
    pending = False
    for line in text.splitlines():
        if line.startswith("$scope "):
            hierarchy.append(line.split()[2])
        elif line == "$upscope $end":
            hierarchy.pop()
        elif line.startswith("$var "):
            _, _, _, code, label, _ = line.split()
            if (tuple(hierarchy) == scope and label in names) or (not hierarchy and label == "smt_step"):
                assert code not in ids
                ids[code] = label
        elif line.startswith("#"):
            if pending:
                samples.append({k: state[k] for k in names})
            pending = False
        elif line.startswith("b"):
            value, code = line[1:].split()
            if code in ids:
                key = ids[code]
                state[key] = int(value, 2)
                pending |= key == "smt_step"
    if pending:
        samples.append({k: state[k] for k in names})
    assert len(samples) >= 1 and set(ids.values()) == {*names, "smt_step"}
    return samples


def cover_transition(text, scope=(TOP,)):
    rows = witness_values(text, scope, ("clk", "rst_n", "d", "q"))
    kinds = set()
    for before, after in zip(rows, rows[1:]):
        if before["clk"] or before["rst_n"] != 1 or before["q"] != 5:
            continue
        if after["rst_n"] and after["clk"] and before["d"] == after["q"] == 13:
            kinds.add("sample_decode_to_debug_flush")
        if after["rst_n"] and not after["clk"] and before["d"] != 5 and after["q"] == 5:
            kinds.add("hold_decode_with_distinct_d")
        if not after["rst_n"] and not after["clk"] and after["q"] == 0:
            kinds.add("asynchronous_reset_from_decode")
    kind, = kinds
    return kind


def verify_counterexample(text):
    path = (TOP + "_mutant", "properties")
    rows = witness_values(text, path, ("rst_n", "d", "q", "observed_q", "fresh", "last_acquired"))
    assert any(r["d"] == r["observed_q"] != r["q"] == (r["last_acquired"] if r["rst_n"] and r["fresh"] else 0)
               for r in rows)
