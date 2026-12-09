"""Reconcile bounded AXI data transactions against the shared #204 ISA oracle."""
from functools import partial

from scripts.oracle_core_memory_pr204 import PROGRAMS, interpret
from scripts.oracle_cva6_boot_signature import read_events, require

READ_DELAYS = (1, 32)


def verify(log, words, *, data_latency):
    expected, _ = interpret(words)
    events, reads = read_events(log, words, admit_data=True)
    require(len(events["AW"]) == len(events["W"]) == len(events["B"]), "unpaired store channels")
    transactions = []
    previous_b = -1
    for aw, w, b in zip(events["AW"], events["W"], events["B"], strict=True):
        aw_cycle, addr, ident, length, size = aw
        w_cycle, payload, mask, last = w
        b_cycle, actual_id = b
        require(length == 0 and size == 2 and last == 1 and actual_id == ident and addr % 4 == 0,
                "AXI word store format")
        shift = addr % 8
        require(mask == 15 << shift and 0 <= addr < 256, "AXI word store byte mask")
        require(previous_b < min(aw_cycle, w_cycle) <= max(aw_cycle, w_cycle) < b_cycle,
                "AXI write completion ordering")
        previous_b = b_cycle
        value = payload >> (8 * shift) & 0xFFFFFFFF
        transactions.append((b_cycle, "store", addr, value, min(aw_cycle, w_cycle)))

    for accepted, response, addr, payload in reads:
        require(addr % 4 == 0 and response - accepted == data_latency, "AXI data response delay")
        transactions.append((response, "load", addr, payload, accepted))

    transactions.sort()
    require(len(transactions) == len(expected), "AXI transaction count differs from ISA oracle")
    memory = {}
    observed = []
    for (cycle, kind, addr, value, accepted), (kind_ref, addr_ref, value_ref, _) in zip(
        transactions, expected, strict=True
    ):
        require((kind, addr) == (kind_ref, addr_ref), "AXI address or order differs from ISA oracle")
        if kind == "load":
            aligned = addr & ~7
            require(value == (memory.get(aligned, 0) | memory.get(aligned + 4, 0) << 32),
                    "AXI data read beat does not reflect oracle memory")
            value = value >> (8 * (addr % 8)) & 0xFFFFFFFF
        else:
            memory[addr] = value_ref
        require(value == value_ref, "signature bytes differ from the ISA oracle")
        observed.append({"type": kind, "address": addr, "word": value,
                         "request_cycle": accepted, "completion_cycle": cycle})
    require(observed[-1]["type"] == "store"
            and observed[-1]["completion_cycle"] + 12 == events["DONE"][0][0], "terminal store")
    return {"read_requests": len(events["AR"]), "read_beats": len(events["R"]),
            "data_latency": data_latency, "transactions": observed, "end_cycle": events["DONE"][0][0]}


def profiles():
    return {
        f"{name}-latency{delay}": (words, (f"+data_latency={delay}", "+signature_address=44"),
                                   partial(verify, data_latency=delay))
        for name, words in PROGRAMS.items() for delay in READ_DELAYS
    }
