"""Compare a bounded RTL illegal trap and its memory effects to the pinned ISA engine."""
from scripts.oracle_core_id_events_pr212 import decode_inputs
from scripts.oracle_core_illegal_pr240 import HANDLER, ILLEGAL, RESUME_PC, SIDE_PC, TRAP_PC
from scripts.oracle_core_trap_pr207 import MRET
from scripts.oracle_external_isa_pr214 import parse_trace
from scripts.oracle_memory_isa_pr230 import verify as verify_memory

SCOPE = "external_isa_illegal_trap_and_memory_provenance"
TRAPS = {ILLEGAL: 3}  # mini-rv32ima reports mcause + 1 in the POSTEXEC callback.


def verify(log, words, case):
    steps, _ = parse_trace(log, words, trapped_instructions=TRAPS)
    effects = verify_memory(log, words, case["memory_records"], trapped_instructions=TRAPS)
    observed = []
    for _, pc, word, status, result in case["id_events"]:
        valid, decoding, illegal, *_ = decode_inputs(status)
        if valid and decoding:
            if illegal:
                assert not (result & 0x20)
            observed.append([pc, word, int(illegal)])
    expected = [[pc, word, int(code != 0)] for pc, word, _, code in steps]
    assert observed[:len(expected)] == expected
    assert all(r == expected[-1] for r in observed[len(expected):])
    traps = [{"pc": pc, "word": word, "handler": next_pc, "mcause": code - 1}
             for pc, word, next_pc, code in steps if code]
    returns = [{"pc": pc, "resume": next_pc} for pc, word, next_pc, _ in steps if word == MRET]
    if traps:
        assert traps == [{"pc": TRAP_PC, "word": ILLEGAL, "handler": HANDLER, "mcause": 2}]
        assert returns == [{"pc": HANDLER + 24, "resume": RESUME_PC}]
        assert case["trap_observation"] is not None and all(r[0] != SIDE_PC for r in expected)
    else:
        assert case["trap_observation"] is None and not returns and any(r[0] == SIDE_PC for r in expected)
    return {"steps": steps, "memory_effects": effects, "exceptions": traps, "returns": returns}
