"""Byte-addressed oracle and EX/LSU evidence for a word crossing one boundary."""
from scripts.oracle_core_boot_pr203 import BOOT, enabled_word, verify_transcript
from scripts.oracle_core_divider_consumer_pr221 import parse_operands
from scripts.oracle_core_memory_provenance_pr229 import parse

SCOPE = "bounded_whole_core_split_word_obi_beats"
PROGRAMS = {
    f"word_offset_{offset}": (0x04000393, 0x123450B7, 0x67808093, 0xFFF00113, 0x0023A023, 0x0023A223,
                              0x0013A023 | (offset << 7), 0x0003A183 | (offset << 20), 0x0003A203, 0x0043A283,
                              0x0033A823, 0x0043AA23, 0x0053AC23, 0x6F)
    for offset in range(4)
}


def reference(offset):
    ram = bytearray(256)
    operations = []

    def access(address, value=None):
        groups = {}
        for i in range(4):
            at = address + i
            groups.setdefault(at & ~3, []).append((i, at & 3))
        result = int.from_bytes(ram[address:address + 4], "little")
        for index, (base, lanes) in enumerate(groups.items()):
            bus_address = address if index == 0 else base
            enable = sum(1 << lane for _, lane in lanes)
            if value is not None:
                for i, lane in lanes:
                    ram[base + lane] = (value >> (8 * i)) & 255
                data = sum(ram[base + lane] << (8 * lane) for _, lane in lanes)
                operations.append(("store", bus_address, data, enable))
            else:
                operations.append(("load", bus_address, int.from_bytes(ram[base:base + 4], "little"), enable))
        return result

    for address in (0x40, 0x44):
        access(address, 0xFFFFFFFF)
    access(0x40 + offset, 0x12345678)
    read_word = access(0x40 + offset)
    assert read_word == 0x12345678
    low, high = access(0x40), access(0x44)
    for address, value in zip((0x50, 0x54, 0x58), (read_word, low, high), strict=True):
        access(address, value)
    return operations


def verify(log, name, words, stalled):
    if words != PROGRAMS[name]:
        raise ValueError(f"unrecognized firmware for {name}")
    offset = int(name[-1])
    lines, operands = parse_operands(log)
    bus, samples = parse("\n".join(lines))
    operations = reference(offset)
    evidence = verify_transcript("\n".join(bus), words, stalled, data_transactions=operations)
    done, = [int(line.split()[1]) for line in bus if line.startswith("CPU_DONE ")]
    assert [s.cycle for s in samples] == [int(line.split()[1]) for line in bus if line.startswith("CPU_STATE ")] + [done]
    beats = 2 if offset else 1
    assert [s.cycle for s in samples if s.bus & 6 == 6] == [int(line.split()[1]) for line in bus
                                                          if line.startswith(("CPU_STORE ", "CPU_LOAD "))]
    assert [s.cycle for s in samples if s.bus & 1] == [int(line.split()[1]) for line in bus
                                                      if line.startswith("CPU_DATA_RESPONSE ")]
    outstanding = 0
    for s in samples:
        grant, response = s.bus & 6 == 6, bool(s.bus & 1)
        assert s.outstanding == outstanding and (not response or outstanding > 0)
        assert grant == bool(s.trans_valid and s.trans_ready)
        outstanding += int(grant) - int(response)
    assert outstanding == 0
    by_cycle = {s.cycle: s for s in samples}
    scoped = []
    for idx, write in ((6, 1), (7, 0)):
        pc = BOOT + 4 * idx
        issue, = [r for r in operands if r[1] == pc]
        cycle, _, word = issue[:3]
        assert word == words[idx]
        edges = [s for s in samples if s.active and s.pc == pc]
        assert edges and [s.cycle for s in edges] == list(range(cycle + 1, edges[-1].cycle + 1))
        accepted = [s for s in edges if s.bus & 6 == 6]
        assert len(accepted) == beats and edges[-1] == accepted[-1]
        phase = 0
        for s in edges:
            assert s.write == write and s.size == 0
            assert (s.misaligned, s.misaligned_ex) == ((1 - phase, phase) if offset else (0, 0))
            assert bool(s.ex_valid and s.ex_ready) == (s.bus & 6 == 6)
            phase += int(s.bus & 6 == 6)
        records = []
        for i, row in enumerate(accepted):
            start = 2 if write else 2 + beats
            kind, address, data, enable = operations[start + i]
            assert (row.address, row.lanes) == (address, enable)
            next_edge = by_cycle[row.cycle + 1]
            assert next_edge.bus & 1
            if write:
                assert enabled_word(row.write_data, row.lanes) == data
            else:
                assert next_edge.read_data == data
            records.append({"address": address, "lanes": enable, "grant_cycle": row.cycle,
                            "response_cycle": row.cycle + 1, "kind": kind, "data": data})
        scoped.append({"pc": pc, "word": word, "id_cycle": cycle, "beats": records})
    return {**evidence, "offset": offset, "split_accesses": scoped, "ex_samples": [list(s) for s in samples]}
