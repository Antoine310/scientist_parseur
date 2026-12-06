"""Join external memory callbacks to instruction steps and compare ordered RTL effects."""
from scripts.oracle_external_isa_pr214 import parse_trace

SCOPE = "external_isa_memory_effects_attributed_to_instruction"


def attributed_operations(log, words, *, trapped_instructions=None):
    instructions, transactions = parse_trace(log, words, trapped_instructions=trapped_instructions)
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
        if trap and trapped_instructions is None:
            raise AssertionError("trap outside aligned memory oracle scope")
        opcode = word & 127
        if not trap and opcode in (0x03, 0x23):
            (kind, address, width, value), = pending
            assert width == 4 and (word >> 12) & 7 == 2
            assert kind == ("store" if opcode == 0x23 else "load")
            callbacks.append({"pc": pc, "word": word, "kind": kind, "address": address, "lanes": 15, "value": value})
        else:
            assert not pending
        pending.clear()
    assert not pending
    return callbacks


def verify(log, words, records, *, trapped_instructions=None):
    expected = attributed_operations(log, words, trapped_instructions=trapped_instructions)
    fields = ("pc", "word", "kind", "address", "lanes", "value")
    actual = [{key: row[key] for key in fields} for row in records]
    assert actual == expected
    return expected
