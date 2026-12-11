"""Reconcile Ibex bus grants and delayed load responses with the #204 oracle."""
from functools import partial

from scripts.oracle_core_boot_pr203 import BOOT, enabled_word
from scripts.oracle_core_memory_pr204 import PROGRAMS, interpret
from scripts.oracle_ibex_boot_signature import FIELDS, read_bus, require

DELAYS = (1, 32)
MEMORY_FIELDS = {**FIELDS, "LOAD": 2, "LOAD_RESPONSE": 2}


def verify(log, words, *, delay):
    expected, branches = interpret(words)
    branch, = branches
    required = set(range(len(words)))
    if branch["taken"]:
        required.remove((branch["source_pc"] - BOOT) // 4 + 1)
    events = read_bus(log, words, fields=MEMORY_FIELDS, required_indices=required)
    stores = [(cycle, "store", addr, enabled_word(word, mask), mask)
              for cycle, addr, word, mask in events["STORE"]]
    load_data = events["LOAD_RESPONSE"]
    require(len(load_data) == len(events["LOAD"]), "load response count")
    loads = []
    for (cycle, addr, mask), (response, returned_addr, word) in zip(events["LOAD"], load_data, strict=True):
        require((cycle + delay, addr) == (response, returned_addr), "load response association or delay")
        loads.append((cycle, "load", addr, word, mask))
    data = sorted(stores + loads)
    require([row[1:] for row in data] == expected, "signature bytes or load payload differ from ISA oracle")
    response_cycles = [cycle + (delay if kind == "load" else 1) for cycle, kind, *_ in data]
    require(events["DATA_RESPONSE"] == [(c,) for c in response_cycles], "data response timing")
    require(all(response < next_request[0] for response, next_request in zip(response_cycles, data[1:])),
            "overlapping data requests")
    end = response_cycles[-1] + 12
    require(events["DONE"] == [(end,)], "terminal store window")
    return {
        "data_delay": delay, "data_transactions": [list(row[1:]) for row in data],
        "request_cycles": [row[0] for row in data], "response_cycles": response_cycles,
        "instruction_accepts": len(events["IF_ACCEPT"]), "instruction_responses": len(events["IF_RESPONSE"]),
        "end_cycle": end,
    }


def profiles():
    return {
        f"{name}-latency{delay}": (words, (f"+data_delay={delay}", "+signature_address=44"),
                                   partial(verify, delay=delay))
        for name, words in PROGRAMS.items() for delay in DELAYS
    }
