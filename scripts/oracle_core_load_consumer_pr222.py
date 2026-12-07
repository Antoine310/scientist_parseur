"""Join an OBI load response to a dependent ADDI admitted into EX."""
from scripts.oracle_core_boot_pr203 import BOOT, NOP, verify_transcript
from scripts.oracle_core_divider_consumer_pr221 import CONSUMER, SIGNATURE, parse_operands
from scripts.oracle_core_memory_pr204 import interpret

SCOPE = "bounded_whole_core_load_consumer_wb_operand"
PREFIX = (0x04000393, 0x01300093, 0x00300193, 0x0013A023, 0x0003A183)
PROGRAMS = {}
DELAYS = {}
for gap, intervening in (("immediate", ()), ("spaced", (NOP, NOP))):
    for delay, latency in (("next", 1), ("delayed", 64)):
        name = f"load_consumer_{gap}_{delay}"
        PROGRAMS[name] = (*PREFIX, *intervening, CONSUMER, SIGNATURE, 0x6F)
        DELAYS[name] = latency


def verify(log, name, words, stalled):
    if words != PROGRAMS[name]:
        raise ValueError(f"unrecognized firmware for {name}")
    bus, operands = parse_operands(log)
    expected, branches = interpret(words)
    assert not branches
    evidence = verify_transcript("\n".join(bus), words, stalled, data_response_delay=DELAYS[name],
                                 data_transactions=expected, expect_data_wait=stalled or DELAYS[name] == 64)
    _, load_address, loaded, _ = expected[1]
    response, = [line.split()[1:] for line in bus if line.startswith("CPU_LOAD_RESPONSE ")]
    response_cycle = int(response[0])
    assert [int(value, 16) for value in response[1:]] == [load_address, loaded]
    waiting = [int(line.split()[1]) for line in bus if line.startswith("CPU_LOAD_WAIT ")]
    if not stalled and DELAYS[name] == 64:
        initial_store = next(int(line.split()[1]) for line in bus if line.startswith("CPU_STORE "))
        assert waiting == list(range(initial_store + 1, initial_store + 64))
        assert response_cycle == initial_store + 65
    else:
        assert len(waiting) == int(stalled)
    index = words.index(CONSUMER)
    consumer, = [row for row in operands if row[1] == BOOT + 4 * index]
    load, = [row for row in operands if row[1] == BOOT + 4 * 4]
    store, = [row for row in operands if row[1] == BOOT + 4 * (index + 1)]
    cycle, _, instruction, ra, selector, raw, selected, _, _, wb_reg, wb_data, operand = consumer
    assert [row[0] for row in operands] == sorted({row[0] for row in operands})
    assert {row[0] for row in operands} <= {int(line.split()[1]) for line in bus if line.startswith("CPU_STATE ")}
    assert load[2] == PREFIX[-1] and store[2] == SIGNATURE
    assert load[0] < response_cycle <= cycle < store[0] and instruction == CONSUMER and ra == 3
    assert selected == operand == loaded
    if cycle == response_cycle:
        assert (selector, raw, wb_reg, wb_data) == (2, 3, ra, loaded)
    else:
        assert (selector, raw) == (0, loaded)
    if "_spaced_" in name:
        assert cycle > response_cycle
    return {**evidence, "load_response_cycle": response_cycle, "operand_samples": operands, "consumer_cycle": cycle,
            "consumer_selector": selector, "consumer_raw_a": raw, "consumer_operand_a": operand}
