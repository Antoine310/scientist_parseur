"""Verify DIV/REM packets and signed, overflow and zero-divisor signatures."""
from scripts.oracle_core_boot_pr203 import verify_transcript


def firmware(initial, operations):
    words = [0x04000393, *initial]  # addi x7,x0,0x40
    for i, (funct3, divisor) in enumerate(operations):
        words.append(0x020081B3 | (divisor << 20) | (funct3 << 12))
        words.append(0x0033A023 | ((i * 4) << 7))
    return (*words, 0x0000006F)


SIGNED_OPS = ((4, 2), (6, 2), (5, 2), (7, 2), (4, 0))
CORNER_OPS = ((4, 2), (6, 2), (5, 0), (6, 0), (7, 0))
PROGRAMS = {
    "division_signed_unsigned": firmware((0xFF900093, 0x00300113), SIGNED_OPS),
    "division_overflow_zero": firmware((0x800000B7, 0xFFF00113), CORNER_OPS),
}
EXPECTED = {
    "division_signed_unsigned": ((1, 0xFFFFFFFE), (3, 0xFFFFFFFF), (0, 0x55555553), (2, 0), (1, 0xFFFFFFFF)),
    "division_overflow_zero": ((1, 0x80000000), (3, 0), (0, 0xFFFFFFFF), (3, 0x80000000), (2, 0x80000000)),
}


def parse_packets(log):
    bus, samples, packets = [], [], []
    packet = None
    for line in log.splitlines():
        if not line.startswith("CPU_DIV "):
            bus.append(line)
            continue
        _, cycle, state, following, operation, input_valid, output_valid, ready, result = line.split()
        cycle, state, following, operation, input_valid, output_valid, ready = map(
            int, (cycle, state, following, operation, input_valid, output_valid, ready))
        result = int(result, 16)
        assert {input_valid, output_valid, ready} <= {0, 1}
        assert set((state, following)) <= {0, 1, 2}
        samples.append([cycle, state, following, operation, input_valid, output_valid, ready, result])
        if state == 0:
            assert packet is None and (following, input_valid, output_valid) == (1, 1, 0)
            packet = {"start_cycle": cycle, "operation": operation, "divide_cycles": 0, "backpressure_cycles": 0}
            continue
        assert packet is not None
        assert samples[-2][0] + 1 == cycle and samples[-2][2] == state
        if state == 1:
            assert not output_valid and following in (1, 2)
            packet["divide_cycles"] += 1
        elif ready:
            assert output_valid and following == 0 and packet["divide_cycles"] > 0
            packet.update(result=result, transfer_cycle=cycle)
            packets.append(packet)
            packet = None
        else:
            assert output_valid and following == 2
            packet["backpressure_cycles"] += 1
    assert packet is None
    return bus, samples, packets


def verify(log, name, words, stalled):
    if words != PROGRAMS[name]:
        raise ValueError(f"unrecognized firmware for {name}")
    expected = EXPECTED[name]
    operations = [("store", 0x40 + 4 * i, result, 15) for i, (_, result) in enumerate(expected)]
    bus, samples, packets = parse_packets(log)
    assert tuple((p["operation"], p["result"]) for p in packets) == expected
    evidence = verify_transcript("\n".join(bus), words, stalled, data_transactions=operations)
    edges = {int(line.split()[1]) for line in bus if line.startswith("CPU_STATE ")}
    assert all(r[0] in edges for r in samples)
    return {**evidence, "divider_samples": samples, "divider_packets": packets}
