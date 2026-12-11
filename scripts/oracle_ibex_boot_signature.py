"""Qualify Ibex instruction grants and signatures from the shared #203 ISA oracle."""
from collections import defaultdict

from scripts.oracle_core_boot_pr203 import NOP, enabled_word, execute

ENTRY = 0x80
ROM_WORDS = 256
FIELDS = {"IF_ACCEPT": 1, "IF_RESPONSE": 2, "STORE": 3, "DATA_RESPONSE": 0, "DONE": 0}


def require(condition, reason):
    if not condition:
        raise ValueError(f"Ibex: {reason}")


def read_bus(log, words, *, fields=FIELDS, required_indices=None):
    events = defaultdict(list)
    previous = -1
    for line in log.splitlines():
        if not line.startswith("IBEX_"):
            continue
        tag, cycle, *payload = line.split()
        name = tag.removeprefix("IBEX_")
        cycle = int(cycle)
        require(not events["DONE"] and previous <= cycle <= 4096, "event timeline")
        require(name in fields and len(payload) == fields[name], "event format")
        events[name].append((cycle, *(int(item, 16) for item in payload)))
        previous = cycle
    require(len(events["DONE"]) == 1, "unique terminal cycle")
    stop = events["DONE"][0][0]
    accepts = events["IF_ACCEPT"]
    require(accepts and accepts[0][1] == ENTRY, "boot entry")
    require(all(b[0] - a[0] >= 2 for a, b in zip(accepts, accepts[1:])), "overlapping instruction requests")
    rom = (*words, *([NOP] * (ROM_WORDS - len(words))))
    expected = []
    for cycle, addr in accepts:
        require(addr % 4 == 0 and ENTRY <= addr < ENTRY + ROM_WORDS * 4, "fetch outside the rom")
        if cycle < stop:
            expected.append((cycle + 1, addr, rom[(addr - ENTRY) // 4]))
    require(events["IF_RESPONSE"] == expected, "instruction response association or payload")
    indices = range(len(words)) if required_indices is None else required_indices
    require({ENTRY + 4 * i for i in indices} <= {addr for _, addr, _ in expected}, "program read coverage")
    return events


def verify(log, words):
    events = read_bus(log, words)
    stores = [[addr, enabled_word(data, mask), mask] for _, addr, data, mask in events["STORE"]]
    require(stores == [list(row) for row in execute(words)], "signature bytes differ from ISA oracle")
    require(len(stores) == 1, "single store profile")
    response = events["STORE"][0][0] + 1
    require(events["DATA_RESPONSE"] == [(response,)] and events["DONE"] == [(response + 12,)], "store response time")
    return {"store_signature": stores, "store_response_cycle": response,
            "instruction_accepts": len(events["IF_ACCEPT"]), "instruction_responses": len(events["IF_RESPONSE"]),
            "end_cycle": response + 12}


def check_mutated_store(log, words, verifier=verify):
    lines = log.splitlines()
    index = max(i for i, line in enumerate(lines) if line.startswith("IBEX_STORE "))
    tag, cycle, addr, data, mask = lines[index].split()
    visible_lane = (int(mask, 16) & -int(mask, 16)).bit_length() - 1
    lines[index] = f"{tag} {cycle} {addr} {int(data, 16) ^ (1 << (8 * visible_lane)):08x} {mask}"
    try:
        verifier("\n".join(lines), words)
    except ValueError as exc:
        require("signature bytes" in str(exc), "negative control failed outside the store comparison")
        return "sampled_write_byte_perturbation_refused"
    raise ValueError("Perturbed Ibex signature accepted")
