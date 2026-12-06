"""Join external memory callbacks to instruction steps and compare ordered RTL effects."""
from scripts.oracle_external_isa_pr214 import parse_trace

SCOPE = "external_isa_memory_effects_attributed_to_instruction"


def attributed_operations(log, words):
    instructions, transactions = parse_trace(log, words)
    callbacks = []
    steps = iter(instructions)
    effects = iter(transactions)
    pending = []
    for line in log.splitlines():
        tag = line.split()[0]
        if tag in ("REF_LOAD", "REF_STORE"):
            pending.append(next(effects))
            continue
        pc, word, _, trap = next(steps)
        assert trap == 0
        opcode = word & 127
        if opcode in (0x03, 0x23):
            (kind, address, width, value), = pending
            assert width == 4 and (word >> 12) & 7 == 2
            assert kind == ("store" if opcode == 0x23 else "load")
            callbacks.append({"pc": pc, "word": word, "kind": kind, "address": address, "lanes": 15, "value": value})
        else:
            assert not pending
        pending.clear()
    assert not pending
    return callbacks


def verify(log, words, records):
    expected = attributed_operations(log, words)
    fields = ("pc", "word", "kind", "address", "lanes", "value")
    actual = [{key: row[key] for key in fields} for row in records]
    assert actual == expected
    return expected
