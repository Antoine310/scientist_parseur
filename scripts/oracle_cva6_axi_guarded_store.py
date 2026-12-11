"""Correlate a fetched conditional store with visible AXI effects."""
from functools import partial

from scripts.oracle_core_branch_store_pr227 import DELAYS, PROGRAMS, SIDE_ADDRESS
from scripts.oracle_core_memory_pr204 import interpret
from scripts.oracle_cva6_axi_memory import verify as verify_memory
from scripts.oracle_cva6_boot_signature import BOOT, read_events, require

GUARDED_PC = BOOT + 24


def verify(log, words, *, scenario):
    require(words == PROGRAMS[scenario], "unrecognized guarded store program")
    _, branches = interpret(words)
    branch, = branches
    evidence = verify_memory(log, words, data_latency=DELAYS[scenario])
    events, _ = read_events(log, words, admit_data=True)
    fetch = [cycle for cycle, addr, *_ in events["R"] if addr & ~7 == GUARDED_PC]
    stores = [row for row in evidence["transactions"] if row["type"] == "store"
              and row["address"] == SIDE_ADDRESS]
    require(fetch and len(stores) == int(not branch["taken"]), "guarded store contrast")
    require(not stores or min(fetch) < stores[0]["request_cycle"], "store before its instruction bytes")
    return {**evidence, "branch_reference": branch, "guarded_pc": GUARDED_PC,
            "guarded_word_fetch_cycles": fetch, "guarded_stores": stores}


def profiles():
    return {
        name: (words, (f"+data_latency={DELAYS[name]}", "+signature_address=44"),
               partial(verify, scenario=name))
        for name, words in PROGRAMS.items()
    }
