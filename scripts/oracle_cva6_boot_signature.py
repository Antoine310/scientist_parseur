"""Reconcile an AXI boot transcript with the same ISA programs used by PR203."""
from collections import defaultdict

from scripts.oracle_core_boot_pr203 import NOP, execute

BOOT = 0x80000000
ROM_WORDS = 256
EVENT_FIELDS = {"AR": 5, "R": 4, "AW": 4, "W": 3, "B": 1, "DONE": 0}


def image(words):
    return "".join(f"{word:08x}\n" for word in (*words, *([NOP] * (ROM_WORDS - len(words))))).encode()


def require(condition, reason):
    if not condition:
        raise ValueError(f"CVA6 boot: {reason}")


def read_events(log, words, *, admit_data=False, fetch_gap=None):
    events = defaultdict(list)
    active = None
    read_program_bytes = set()
    data_reads = []
    last_cycle = -1
    rom = [int(line, 16) for line in image(words).splitlines()]
    for line in log.splitlines():
        if not line.startswith("BOOT_"):
            continue
        tag, cycle, *fields = line.split()
        name = tag.removeprefix("BOOT_")
        cycle = int(cycle)
        require(not events["DONE"] and cycle >= last_cycle and cycle <= 4096, "event timeline")
        last_cycle = cycle
        require(name in EVENT_FIELDS and len(fields) == EVENT_FIELDS[name], "event format")
        values = tuple(int(field, 16) for field in fields)
        events[name].append((cycle, *values))
        if name == "AR":
            addr, ident, length, size, burst = values
            require(active is None and 0 <= size <= 3 and length <= 15 and burst in (1, 2),
                    "unsupported or overlapping read request")
            require(addr % (1 << size) == 0, "unexpected unaligned read address")
            span = (length + 1) << size
            require(burst == 1 or span & (span - 1) == 0, "invalid wrap burst")
            base = addr // span * span if burst == 2 else addr
            addresses = [base + (addr - base + (i << size)) % span for i in range(length + 1)]
            active = (cycle, ident, iter(addresses), length + 1, size, length)
            previous_beat = None
        elif name == "R":
            require(active is not None, "unsolicited read response")
            requested, ident, addresses, remaining, size, length = active
            addr, actual_id, data, last = values
            require(cycle > requested and addr == next(addresses)
                    and actual_id == ident and last == int(remaining == 1), "read response association")
            aligned = addr & ~7
            if admit_data and aligned < 256:
                require(length == 0 and size == 2, "data read outside the single-word contract")
                data_reads.append((requested, cycle, addr, data))
            else:
                require(BOOT <= aligned < BOOT + ROM_WORDS * 4, "read outside the declared boot ROM")
                if fetch_gap is not None:
                    due = requested + 1 if previous_beat is None else previous_beat + 1 + fetch_gap
                    require(cycle == due, "fetch beat cadence")
                index = (aligned - BOOT) // 4
                require(data == (rom[index] | rom[index + 1] << 32), "read response image")
                read_program_bytes.update(range(aligned, aligned + 8))
            previous_beat = cycle
            active = None if remaining == 1 else (requested, ident, addresses, remaining - 1, size, length)

    require(len(events["DONE"]) == 1, "unique terminal observation required")
    require(active is None and events["AR"] and events["AR"][0][1] == BOOT, "boot entry or unfinished read burst")
    require(set(range(BOOT, BOOT + 4 * len(words))) <= read_program_bytes, "program read coverage")
    return events, data_reads


def verify(log, words, *, fetch_gap=None):
    events, _ = read_events(log, words, fetch_gap=fetch_gap)
    require(len(events["AW"]) == len(events["W"]) == len(events["B"]) == 1,
            "exactly one completed store required")
    aw_cycle, addr, ident, length, size = events["AW"][0]
    w_cycle, payload, mask, last = events["W"][0]
    b_cycle, actual_id = events["B"][0]
    require(length == 0 and size == 2 and last == 1 and 0 < mask < 256 and actual_id == ident,
            "single architectural word store expected")
    require(max(aw_cycle, w_cycle) < b_cycle and events["DONE"][0][0] == b_cycle + 12,
            "store cycle ordering")

    signature = execute(words)
    require(len(signature) == 1 and signature[0][0] == addr, "write address differs from the ISA oracle")
    expected = []
    for address, word, lanes in signature:
        expected.extend((address + lane, (word >> (8 * lane)) & 255)
                        for lane in range(4) if lanes & (1 << lane))
    visible = [((addr & ~7) + lane, (payload >> (8 * lane)) & 255)
               for lane in range(8) if mask & (1 << lane)]
    require(visible == expected, "signature bytes differ from the ISA oracle")
    return {
        "read_requests": len(events["AR"]), "read_beats": len(events["R"]),
        "write_address": addr, "write_mask": mask, "store_bytes": [list(row) for row in visible],
        "write_address_cycle": aw_cycle, "write_data_cycle": w_cycle, "write_response_cycle": b_cycle,
        "end_cycle": events["DONE"][0][0],
    }


def check_mutated_write(log, words, verifier=verify):
    rows = log.splitlines()
    index = max(i for i, row in enumerate(rows) if row.startswith("BOOT_W "))
    tag, cycle, payload, mask, last = rows[index].split()
    first_lane = (int(mask, 16) & -int(mask, 16)).bit_length() - 1
    rows[index] = f"{tag} {cycle} {int(payload, 16) ^ (1 << (8 * first_lane)):016x} {mask} {last}"
    try:
        verifier("\n".join(rows), words)
    except ValueError as exc:
        require("signature bytes" in str(exc), "negative control failed outside the signature test")
        return "sampled_write_byte_perturbation_refused"
    raise ValueError("Perturbed signature accepted")
