"""Restricted RV32I architectural oracle and independent OBI transcript checks."""
from collections import defaultdict

BOOT = 0x100
NOP = 0x00000013
PROGRAMS = {
    "add_subtract_immediate": (0x00700093, 0xFFD00113, 0x002081B3, 0x04302023, 0x0000006F),
    "change_addend": (0x00800093, 0xFFD00113, 0x002081B3, 0x04302023, 0x0000006F),
}


def signed(value, width):
    sign = 1 << (width - 1)
    return (value ^ sign) - sign


def execute(words):
    """Model exact instructions through the terminal jal x0,0."""
    reg = [0] * 32
    stores = []
    for pc, word in enumerate(words):
        opcode, funct3, funct7 = word & 127, word >> 12 & 7, word >> 25
        rd, a, b = word >> 7 & 31, word >> 15 & 31, word >> 20 & 31
        if (opcode, funct3) == (0x13, 0):
            reg[rd] = (reg[a] + signed(word >> 20, 12)) & 0xFFFFFFFF
        elif (opcode, funct3, funct7) == (0x33, 0, 0):
            reg[rd] = (reg[a] + reg[b]) & 0xFFFFFFFF
        elif (opcode, funct3) == (0x23, 2):
            address = (reg[a] + signed((word >> 25 << 5) | rd, 12)) & 0xFFFFFFFF
            if address % 4:
                raise ValueError("unaligned store outside oracle domain")
            stores.append((address, reg[b], 15))
        elif word == 0x0000006F and pc == len(words) - 1:
            return stores
        else:
            raise ValueError(f"instruction outside oracle domain: {word:08x}")
        reg[0] = 0
    raise ValueError("missing terminal jal")


def enabled_word(value, enable):
    return value & sum(0xFF << (8 * lane) for lane in range(4) if enable & (1 << lane))


def verify_transcript(log, words, stalled, *, data_transactions=None, expected_fetch=None, rom_words=64,
                      sleeping_cycles=(), data_response_delay=1, expect_data_wait=None, load_response_delay=None, load_response_delays=None, store_response_delays=None):
    events = defaultdict(list)
    hex_fields = {"IF_ACCEPT", "IF_RESPONSE", "IF_WAIT", "STORE", "DATA_WAIT",
                  "LOAD", "LOAD_WAIT", "LOAD_RESPONSE"}
    allowed = {*hex_fields, "DATA_RESPONSE", "STATE", "RESET_RELEASE", "FETCH_ENABLE", "DONE"}
    for line in log.splitlines():
        if not line.startswith("CPU_"):
            continue
        tag, cycle, *fields = line.split()
        name = tag.removeprefix("CPU_")
        assert name in allowed
        events[name].append((int(cycle), *(int(x, 16 if name in hex_fields else 10) for x in fields)))
    release, = events["RESET_RELEASE"]
    enabled, = events["FETCH_ENABLE"]
    done, = events["DONE"]
    assert release[0] < enabled[0] < done[0]
    request, response = events["IF_ACCEPT"], events["IF_RESPONSE"]
    assert request and request[0][1] == BOOT
    assert all(cycle >= enabled[0] for cycle, *_ in request)
    in_flight = request[:-1] if request[-1][0] == done[0] else request
    assert response == [(c + 1, address, word) for c, address, word in in_flight]
    for _, address, word in request:
        assert BOOT <= address < BOOT + 4 * rom_words and address % 4 == 0
        index = (address - BOOT) // 4
        assert word == (words[index] if index < len(words) else NOP)
    addresses = {address for _, address, _ in response}
    expected = {BOOT + 4 * i for i in range(len(words))} if expected_fetch is None else expected_fetch
    assert expected <= addresses
    data = sorted((cycle, tag.lower(), addr, enabled_word(value, be) if tag == "STORE" else value, be)
                  for tag in ("STORE", "LOAD") for cycle, addr, value, be in events[tag])
    expected = [("store", *item) for item in execute(words)] if data_transactions is None else data_transactions
    assert [row[1:] for row in data] == expected
    explicit_load_delays = load_response_delays is not None or load_response_delay is not None
    if load_response_delays is None:
        load_response_delays = [1 if load_response_delay is None else load_response_delay] * len(events["LOAD"])
    else:
        assert load_response_delay is None and len(load_response_delays) == len(events["LOAD"])
    assert all(delay >= 1 for delay in load_response_delays)
    per_load = dict(zip((row[0] for row in events["LOAD"]), load_response_delays, strict=True))
    per_store = {}
    if store_response_delays is not None:
        assert len(store_response_delays) == len(events["STORE"]) and all(d >= 1 for d in store_response_delays)
        per_store = dict(zip((row[0] for row in events["STORE"]), store_response_delays, strict=True))
    explicit = {**(per_load if explicit_load_delays else {}), **per_store}
    assert events["DATA_RESPONSE"] == [(c + explicit.get(c, data_response_delay if index == 0 else 1),)
                                       for index, (c, *_) in enumerate(data)]
    assert events["LOAD_RESPONSE"] == [(c + per_load[c], address, value)
                                       for c, address, value, _ in events["LOAD"]]
    assert bool(events["IF_WAIT"]) == stalled
    if expect_data_wait is None:
        expect_data_wait = stalled
    assert bool(events["DATA_WAIT"] or events["LOAD_WAIT"]) == expect_data_wait
    for waiting, granted in (("IF_WAIT", "IF_ACCEPT"), ("DATA_WAIT", "STORE"), ("LOAD_WAIT", "LOAD")):
        grants = {c: fields for c, *fields in events[granted]}
        waits = {c: fields for c, *fields in events[waiting]}
        for cycle, fields in waits.items():
            if cycle == done[0]:
                continue
            following = grants.get(cycle + 1)
            if waiting == "LOAD_WAIT" and following is not None:
                following = [following[0], following[2]]
            following = waits.get(cycle + 1, following)
            assert following is not None and following[:len(fields)] == fields
    states = events["STATE"]
    assert states
    expected_edges = set(range(states[0][0], done[0])) - set(sleeping_cycles)
    assert [c for c, *_ in states] == sorted(expected_edges)
    assert all(d == post for _, _, d, post in states)
    assert all(before[-1] == after[1] for before, after in zip(states, states[1:]))
    changes = [(old, post) for _, old, _, post in states if old != post]
    assert changes[:3] == [(0, 1), (1, 4), (4, 5)]
    result = {"store_signature": [[addr, enabled_word(value, be), be] for _, addr, value, be in events["STORE"]],
              "cycles_until_done": done[0],
            "instruction_accepts": len(request), "instruction_responses": len(response),
            "outstanding_fetches_at_stop": len(request) - len(response),
            "instruction_waits": len(events["IF_WAIT"]), "data_waits": len(events["DATA_WAIT"]),
            "state_edges": len(states), "startup_state_changes": [list(r) for r in changes[:3]]}
    if data_transactions is not None:
        result.update(loads=[list(row[1:]) for row in events["LOAD"]], load_waits=len(events["LOAD_WAIT"]),
                      data_transactions=[list(row[1:]) for row in data])
    return result
