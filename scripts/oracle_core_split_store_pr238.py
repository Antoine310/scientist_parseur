"""Track the two memory words at the acceptance edges of a split store."""
from scripts.oracle_core_split_half_pr232 import PROGRAMS as HALF, reference as half_reference
from scripts.oracle_core_split_word_pr231 import PROGRAMS as WORD, reference as word_reference, verify_footprint

SCOPE = "bounded_split_store_visibility_in_test_memory"
DELAY = 8
PROGRAMS = {**{f"store_visible_word_{offset}": WORD[f"word_offset_{offset}"] for offset in range(4)},
            **{f"store_visible_half_{offset}": HALF[f"half_negative_{offset}"] for offset in (1, 3)}}


def replay_ram(samples, operations):
    assert operations.keys() <= {row[0] for row in samples}
    visible = [0, 0]
    for cycle, lo_before, hi_before, lo_after, hi_after in samples:
        assert [lo_before, hi_before] == visible
        if cycle in operations:
            index, data, lanes = operations[cycle]
            mask = sum(255 << (8 * lane) for lane in range(4) if lanes & (1 << lane))
            visible[index] = (visible[index] & ~mask) | (data & mask)
        assert [lo_after, hi_after] == visible
    return visible


def verify(log, name, words, stalled):
    if words != PROGRAMS[name]:
        raise ValueError(f"unrecognized firmware for {name}")
    offset = int(name[-1])
    half = "_half_" in name
    crosses = offset == 3 if half else offset != 0
    beats = 2 if crosses else 1
    operations = half_reference(offset, 0x80E5) if half else word_reference(offset)
    store_delays = [1] * sum(op[0] == "store" for op in operations)
    if beats == 2:
        store_delays[2] = DELAY
    bus, samples = [], []
    for line in log.splitlines():
        if line.startswith("CPU_MEM_VIS "):
            _, cycle, *state = line.split()
            samples.append([int(cycle), *[int(v, 16) for v in state]])
        else:
            bus.append(line)
    evidence = verify_footprint("\n".join(bus), words, stalled, offset, operations, ((6, 2),), beats,
                                memory_size=int(half), store_response_delays=store_delays, expect_data_wait=stalled or beats == 2)
    edges = [int(line.split()[1]) for line in bus if line.startswith("CPU_STATE ")]
    assert [row[0] for row in samples] == edges
    grants = {}
    for line in bus:
        if line.startswith("CPU_STORE "):
            _, cycle_s, address_s, value_s, lanes_s = line.split()
            address, value, lanes = map(lambda v: int(v, 16), (address_s, value_s, lanes_s))
            if 0x40 <= address < 0x48:
                grants[int(cycle_s)] = ((address - 0x40) // 4, value, lanes)
    final_values = replay_ram(samples, grants)
    assert final_values == [row[1] for row in evidence["store_signature"][-2:]]
    access, = evidence["split_accesses"]
    first = access["beats"][0]
    first_grant = first["grant_cycle"]
    at_grant = {row[0]: row[1:] for row in samples}
    assert at_grant[first_grant][:2] == [0xFFFFFFFF, 0xFFFFFFFF]
    intermediate = None
    if beats == 2:
        second = access["beats"][1]
        second_grant = second["grant_cycle"]
        assert second_grant == first["response_cycle"] == first_grant + DELAY
        intermediate = [final_values[0], 0xFFFFFFFF]
        assert at_grant[first_grant][2:] == intermediate
        assert all(at_grant[c] == intermediate * 2 for c in range(first_grant + 1, second_grant))
        assert at_grant[second_grant] == [*intermediate, *final_values]
    else:
        assert at_grant[first_grant][2:] == final_values
    return {**evidence, "ram_samples": samples, "intermediate": intermediate, "final_visible_words": final_values,
            "intermediate_fronts": DELAY if intermediate else 0}
