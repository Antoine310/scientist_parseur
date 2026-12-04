"""Contrast same and different write destinations while a load is outstanding."""
from scripts.oracle_core_boot_pr203 import BOOT, verify_transcript
from scripts.oracle_core_divider_consumer_pr221 import parse_operands
from scripts.oracle_core_load_consumer_pr222 import PREFIX
from scripts.oracle_core_memory_pr204 import interpret

SCOPE = "bounded_whole_core_load_write_after_write_admission"
CONSUMER = 0x00718293
PROGRAMS = {}
DELAYS = {}
for dest, register in (("same", 3), ("other", 4)):
    for delay, latency in (("next", 1), ("delayed", 32)):
        name = f"load_waw_{dest}_{delay}"
        PROGRAMS[name] = (*PREFIX, 0x00700013 | (register << 7), CONSUMER, 0x0053A223, 0x6F)
        DELAYS[name] = latency


def verify(log, name, words, stalled):
    if words != PROGRAMS[name]:
        raise ValueError(f"unrecognized firmware for {name}")
    lines, operands = parse_operands(log)
    bus, samples = [], []
    for line in lines:
        if line.startswith("CPU_WAW "):
            _, cycle, pc, word, *fields = line.split()
            samples.append([int(cycle), int(pc, 16), int(word, 16), *map(int, fields[:-2]),
                            *[int(v, 16) for v in fields[-2:]]])
        else:
            bus.append(line)
    operations, branches = interpret(words)
    assert not branches
    evidence = verify_transcript("\n".join(bus), words, stalled, load_response_delay=DELAYS[name],
                                 data_transactions=operations)
    accepted, = [int(line.split()[1]) for line in bus if line.startswith("CPU_LOAD ")]
    response, = [int(line.split()[1]) for line in bus if line.startswith("CPU_LOAD_RESPONSE ")]
    candidate = [r for r in samples if r[1] == BOOT + 20]
    consumer = [r for r in samples if r[1] == BOOT + 24]
    update, = [r for r in candidate if r[3]]
    consume, = [r for r in consumer if r[3]]
    observed, = [r for r in operands if r[1] == BOOT + 24]
    assert [(r[0], r[1], r[2]) for r in operands] == [(r[0], r[1], r[2]) for r in samples if r[3]]
    destination = (words[5] >> 7) & 31
    assert all(r[2] == words[5] and r[6:9] == [destination, 1, 3] for r in candidate)
    assert all(r[2] == CONSUMER and r[6:9] == [5, 1, 3] for r in consumer)
    assert all(not r[3] and r[4] for r in candidate[:-1] + consumer[:-1])
    assert candidate[-1] == update and consumer[-1] == consume
    assert consume[0] == observed[0] and observed[3] == 3 and observed[6] == observed[11]
    same = destination == 3
    assert observed[11] == (7 if same else 19)
    if stalled:
        assert len(candidate) == len(consumer) == 1 and response < update[0] < consume[0]
    elif same:
        assert update[0] == response and consume[0] == response + 1
        assert [r[0] for r in candidate[:-1]] == list(range(accepted, response)) and len(consumer) == 1
        assert not consume[10] and consume[9] and observed[4:7] == [1, 19, 7]
    else:
        assert update[0] == accepted and consume[0] == response and len(candidate) == 1
        assert [r[0] for r in consumer[:-1]] == list(range(accepted + 1, response))
        assert consume[9:13] == [1, 1, 7, 19] and observed[4] == 2 and observed[7:11] == [4, 7, 3, 19]
        assert observed[5] == (3 if DELAYS[name] == 1 else 0)
    return {**evidence, "load_response_cycle": response, "writer_admission_cycle": update[0],
            "consumer_admission_cycle": consume[0], "writer_hazard_edges": len(candidate) - 1,
            "consumer_hazard_edges": len(consumer) - 1, "waw_samples": samples, "operand_samples": operands}
