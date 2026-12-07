"""Reconcile a suppressed store and its OBI transactions against a paired branch."""
from scripts.oracle_core_branch_load_pr226 import DELAYS as BRANCH_DELAYS, PROGRAMS as BRANCH_PROGRAMS, verify_branch

SCOPE = "bounded_whole_core_branch_store_suppression"
SIDE_ADDRESS = 0x48
SIDE_STORE = 0x0013A423  # SW x1,8(x7)
PROGRAMS = {name.replace("branch_load", "branch_store"): (*words[:6], SIDE_STORE, *words[7:])
            for name, words in BRANCH_PROGRAMS.items()}
DELAYS = {name.replace("branch_load", "branch_store"): cycles for name, cycles in BRANCH_DELAYS.items()}


def verify(log, name, words, stalled):
    if words != PROGRAMS[name]:
        raise ValueError(f"unrecognized firmware for {name}")
    evidence = verify_branch(log, words, stalled, DELAYS[name], has_side_store=True)
    selected = evidence["branch_reference"]["taken"]
    requests = []
    responses = []
    for line in log.splitlines():
        if line.startswith(("CPU_STORE ", "CPU_DATA_WAIT ")):
            tag, c, addr, value, be = line.split()
            if int(addr, 16) == SIDE_ADDRESS:
                requests.append([tag, int(c), *[int(v, 16) for v in (addr, value, be)]])
        if line.startswith("CPU_DATA_RESPONSE "):
            responses.append(int(line.split()[1]))
    if selected:
        assert not requests
        response = None
    else:
        grant, = [r for r in requests if r[0] == "CPU_STORE"]
        assert all(r[2:] == [SIDE_ADDRESS, 19, 15] for r in requests)
        admit, = evidence["fallthrough_admissions"]
        assert admit[0] < grant[1]
        response = grant[1] + 1
        assert response in responses
        waits = [r[1] for r in requests if r[0] == "CPU_DATA_WAIT"]
        if DELAYS[name] == 32 and not stalled:
            assert admit[0] < evidence["load_response_cycle"] == grant[1]
            assert waits == list(range(admit[0] + 1, grant[1])) and len(waits) == 30
        else:
            assert evidence["load_response_cycle"] < grant[1]
            assert waits == ([grant[1] - 1] if stalled else [])
    assert evidence["store_signature"][-1] == [0x44, 26, 15]
    return {**evidence, "side_store_requests": requests, "side_store_response": response}
