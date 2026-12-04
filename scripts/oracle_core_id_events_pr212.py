"""Reconcile sampled ID performance events with exact directed RV32I images."""
from scripts.oracle_core_boot_pr203 import BOOT, verify_transcript
from scripts.oracle_core_memory_pr204 import PROGRAMS as BRANCHES, interpret
from scripts.oracle_core_trap_pr207 import PROGRAMS as TRAPS, ROM_WORDS, verify as trap_evidence

PROGRAMS = BRANCHES | TRAPS
EXPECTED_ADMITTED = {
    "branch_taken": (0x100, 0x104, 0x108, 0x10C, 0x110, 0x114, 0x11C, 0x120, 0x124),
    "branch_not_taken": tuple(range(0x100, 0x128, 4)),
    "ecall": (*range(0x100, 0x110, 4), *range(0x200, 0x21C, 4), *range(0x114, 0x120, 4)),
    "nop_control": tuple(range(0x100, 0x120, 4)),
}


def decode_inputs(value):
    assert 0 <= value < 128
    return tuple(value >> bit & 1 for bit in range(6, -1, -1))


def verify(log, name, words, stalled):
    if words != PROGRAMS[name]:
        raise ValueError(f"unrecognized firmware for {name}")
    bus, events = [], []
    for line in log.splitlines():
        if line.startswith("CPU_ID_EVENT "):
            _, cycle, pc, word, status, result = line.split()
            events.append((int(cycle), *(int(field, 16) for field in (pc, word, status, result))))
        else:
            bus.append(line)
    if name in TRAPS:
        evidence = trap_evidence("\n".join(bus), words, stalled)
    else:
        transactions, _ = interpret(words)
        evidence = verify_transcript("\n".join(bus), words, stalled, data_transactions=transactions)
    edges = [int(line.split()[1]) for line in bus if line.startswith("CPU_STATE ")]
    assert [row[0] for row in events] == edges
    admitted, exclusions, decoded_ecalls, branches, taken = [], [], [], [], []
    for cycle, pc, word, status, result in events:
        valid, decoding, illegal, ebreak, ecall, old_branch, decision = decode_inputs(status)
        count = bool(valid and decoding and not (illegal or ebreak or ecall))
        opcode = word & 127
        expected = ((int(count) << 5) | (int(count and opcode == 0x03) << 4)
                    | (int(count and opcode == 0x23) << 3) | (int(count and opcode == 0x6F) << 2)
                    | (int(count and opcode == 0x63) << 1) | (old_branch & decision))
        assert result == expected, (name, cycle, pc, word, status, result, expected)
        if count:
            index, offset = divmod(pc - BOOT, 4)
            assert 0 <= index < len(words) and not offset and word == words[index]
            admitted.append([cycle, pc, word])
        if valid and decoding and (illegal or ebreak or ecall):
            exclusions.append([cycle, pc, word, status, result])
        if ecall and word == 0x73 and pc == 0x110:
            decoded_ecalls.append(cycle)
        if result & 2:
            branches.append(cycle)
        if result & 1:
            taken.append(cycle)
    prefix = EXPECTED_ADMITTED[name]
    pcs = [row[1] for row in admitted]
    assert tuple(pcs[:len(prefix)]) == prefix, (name, pcs, prefix)
    assert all(pc == prefix[-1] for pc in pcs[len(prefix):])
    assert len(exclusions) == int(name == "ecall") and all(row[1:3] == [0x110, 0x73] for row in exclusions)
    assert branches == [row[0] for row in admitted if row[2] & 127 == 0x63]
    assert taken == ([branches[0] + 1] if name == "branch_taken" else [])
    return {**evidence, "event_trace": [list(r) for r in events], "admitted": admitted,
            "qualifying_exclusions": exclusions, "decoded_ecall_cycles": decoded_ecalls,
            "branch_event_cycles": branches, "taken_event_cycles": taken}
