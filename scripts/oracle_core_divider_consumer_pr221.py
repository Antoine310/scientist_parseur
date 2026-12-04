"""Differentiate register reads from the operand selected for a DIV consumer."""
from scripts.oracle_core_boot_pr203 import BOOT, NOP
from scripts.oracle_core_divider_backpressure_pr218 import WORDS, verify_response

SCOPE = "bounded_whole_core_divider_consumer_operand"
CONSUMER = 0x00718213  # ADDI x4,x3,7
SIGNATURE = 0x0043A223  # SW x4,4(x7)
PROGRAMS = {}
DELAYS = {}
for gap, intervening in (("immediate", ()), ("spaced", (NOP, NOP))):
    for delay, latency in (("next", 1), ("delayed", 64)):
        name = f"divider_consumer_{gap}_{delay}"
        PROGRAMS[name] = (*WORDS[:5], *intervening, CONSUMER, SIGNATURE, WORDS[-1])
        DELAYS[name] = latency


def parse_operands(log):
    lines, operands = [], []
    for line in log.splitlines():
        if line.startswith("CPU_FWD "):
            _, cycle, pc, word, ra, select, raw, forwarded, xa, xd, wa, wd, operand = line.split()
            operands.append([int(cycle), int(pc, 16), int(word, 16), int(ra), int(select),
                             int(raw, 16), int(forwarded, 16), int(xa), int(xd, 16), int(wa),
                             int(wd, 16), int(operand, 16)])
        else:
            lines.append(line)
    return lines, operands


def verify(log, name, words, stalled):
    if words != PROGRAMS[name]:
        raise ValueError(f"unrecognized firmware for {name}")
    lines, operands = parse_operands(log)
    expected = 19 // 3
    consumer_index = words.index(CONSUMER)
    addend = words[consumer_index] >> 20
    evidence = verify_response("\n".join(lines), words, stalled, DELAYS[name],
                               [("store", 0x40, 19, 15), ("store", 0x44, expected + addend, 15)])
    incoming, = [row for row in operands if row[1] == BOOT + 4 * consumer_index]
    cycle, _, instruction, ra, selector, raw, forwarded, ex_rd, ex_data, _, _, operand = incoming
    divide, = [row for row in operands if row[1] == BOOT + 4 * 4]
    store, = [row for row in operands if row[1] == BOOT + 4 * (consumer_index + 1)]
    packet = evidence["divider_packet"]
    transfer = packet["transfer_cycle"]
    assert divide[2] == WORDS[4] and divide[0] + 1 == packet["start_cycle"]
    assert [row[0] for row in operands] == sorted({row[0] for row in operands})
    edges = {int(line.split()[1]) for line in lines if line.startswith("CPU_STATE ")}
    assert {row[0] for row in operands} <= edges
    assert instruction == CONSUMER and ra == ((instruction >> 15) & 31)
    assert transfer <= cycle < store[0] < evidence["signature_store_grant"]
    assert store[2] == SIGNATURE
    assert forwarded == operand == expected
    if cycle == transfer:
        assert (selector, ex_rd, ex_data) == (1, 3, expected)
        assert raw == (expected if packet["backpressure_cycles"] else 3)
    else:
        assert selector == 0 and raw == expected
    if "_spaced_" in name:
        assert cycle >= transfer + 2
    return {**evidence, "operand_samples": operands, "consumer_cycle": cycle, "consumer_selector": selector,
            "consumer_raw_a": raw, "consumer_operand_a": operand}
