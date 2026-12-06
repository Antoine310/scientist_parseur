"""Reconcile a directed illegal-instruction trap with an older load and a skipped store."""
from scripts.oracle_core_boot_pr203 import BOOT, NOP, verify_transcript
from scripts.oracle_core_divider_consumer_pr221 import parse_operands
from scripts.oracle_core_id_events_pr212 import decode_inputs
from scripts.oracle_core_memory_provenance_pr229 import parse, provenance
from scripts.oracle_core_trap_pr207 import HANDLER, MRET, ROM_WORDS

SCOPE = "bounded_illegal_instruction_trap_with_older_load"
ILLEGAL = 0x00002063  # branch opcode with reserved funct3=010
TRAP_PC, SIDE_PC, RESUME_PC = 0x118, 0x11C, 0x120
HANDLER_WORDS = (0x34202273, 0x0043A823, 0x341022F3, 0x0053AA23, 0x00828293, 0x34129073, MRET)


def image(trap):
    main = (0x20000093, 0x30509073, 0x04000393, 0x01300093, 0x0013A023, 0x0003A183,
            ILLEGAL if trap else NOP, 0x0013A423, 0x00718213, 0x0043A223, 0x6F)
    head = main + (NOP,) * ((HANDLER - BOOT) // 4 - len(main)) + HANDLER_WORDS
    return head + (NOP,) * (ROM_WORDS - len(head))


PROGRAMS = {f"illegal_{kind}_{latency}": image(trap) for kind, trap in (("trap", True), ("nop", False))
            for latency in (1, 32)}


def reference(trap):
    memory = [(0x110, "store", 0x40, 19, 15), (0x114, "load", 0x40, 19, 15)]
    if trap:
        memory.extend(((0x204, "store", 0x50, 2, 15), (0x20C, "store", 0x54, TRAP_PC, 15)))
    else:
        memory.append((SIDE_PC, "store", 0x48, 19, 15))
    memory.append((0x124, "store", 0x44, 26, 15))
    return memory


def verify(log, name, words, stalled):
    if words != PROGRAMS[name]:
        raise ValueError(f"unrecognized firmware for {name}")
    trap = words[(TRAP_PC - BOOT) // 4] == ILLEGAL
    latency = int(name.rsplit("_", 1)[-1])
    lines, operands = parse_operands(log)
    lines, samples = parse("\n".join(lines))
    events, bus = [], []
    for line in lines:
        if line.startswith("CPU_ID_EVENT "):
            _, cycle, *fields = line.split()
            events.append([int(cycle), *[int(v, 16) for v in fields]])
        else:
            bus.append(line)
    expected = reference(trap)
    expected_fetch = set(range(BOOT, 0x12C, 4)) - ({SIDE_PC} if trap else set())
    if trap:
        expected_fetch.update(HANDLER + 4*i for i in range(len(HANDLER_WORDS)))
    evidence = verify_transcript("\n".join(bus), words, stalled, data_transactions=[row[1:] for row in expected],
                                 expected_fetch=expected_fetch, rom_words=ROM_WORDS, load_response_delay=latency)
    states = {int(c): [int(q), int(d)] for _, c, q, d, _ in (line.split() for line in bus if line.startswith("CPU_STATE "))}
    done, = [int(line.split()[1]) for line in bus if line.startswith("CPU_DONE ")]
    assert [s.cycle for s in samples] == [*states, done] and [r[0] for r in events] == list(states)
    transactions = provenance(samples, operands)
    assert [(r["pc"], r["kind"], r["address"], r["value"], r["lanes"]) for r in transactions] == expected
    assert [r["grant_cycle"] for r in transactions] == [int(line.split()[1]) for line in bus
                                                        if line.startswith(("CPU_STORE ", "CPU_LOAD "))]
    assert [r["response_cycle"] for r in transactions] == [int(line.split()[1]) for line in bus
                                                           if line.startswith("CPU_DATA_RESPONSE ")]
    older = transactions[1]
    flagged = [r for r in events if decode_inputs(r[3])[:3] == (1, 1, 1)]
    fetch = [[int(c), int(pc, 16)] for _, c, pc, _ in (line.split() for line in bus if line.startswith("CPU_IF_ACCEPT "))]
    side_requests = [line for line in bus if line.startswith(("CPU_STORE ", "CPU_DATA_WAIT ")) and
                     int(line.split()[2], 16) == 0x48]
    side_fetches = [int(line.split()[1]) for line in bus if line.startswith("CPU_IF_RESPONSE ")
                    and int(line.split()[2], 16) == SIDE_PC]
    assert len(side_fetches) == 1
    target, = [r for r in operands if r[1] == RESUME_PC]
    assert target[-1] == 19
    trap_evidence = None
    if trap:
        event, = flagged
        assert event[1:] == [TRAP_PC, ILLEGAL, 0x70, 0] and states[event[0]] == [5, 8]
        if not stalled:
            assert event[0] == older["grant_cycle"] < older["response_cycle"]
            assert all(states[c] == [8, 8] for c in range(event[0] + 1, older["response_cycle"] + 1))
        else:
            assert event[0] > older["response_cycle"]
        handler_fetch = next(c for c, pc in fetch if pc == HANDLER)
        assert older["response_cycle"] < handler_fetch < transactions[2]["grant_cycle"]
        returned, = [r for r in operands if r[1] == HANDLER + 24 and r[2] == MRET]
        assert target[0] > returned[0] > transactions[3]["grant_cycle"]
        assert not side_requests and all(r[1] != SIDE_PC for r in operands)
        trap_evidence = {"illegal_decode_cycle": event[0], "older_load_response_cycle": older["response_cycle"],
                         "handler_fetch_cycle": handler_fetch, "mret_id_cycle": returned[0], "resume_id_cycle": target[0]}
    else:
        assert not flagged and side_requests and all(pc < HANDLER for _, pc in fetch)
    return {**evidence, "trap_observation": trap_evidence, "memory_records": transactions, "id_events": events,
            "side_fetch_cycle": side_fetches[0]}
