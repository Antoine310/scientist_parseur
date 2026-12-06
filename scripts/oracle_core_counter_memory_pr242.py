"""Join the split load's qualified ID event, counter update and final memory response."""
from scripts.oracle_core_boot_pr203 import NOP
from scripts.oracle_core_id_events_pr212 import decode_inputs
from scripts.oracle_core_minstret_pr213 import counter_step, parse_sample
from scripts.oracle_core_split_latency_pr234 import LATENCY
from scripts.oracle_core_split_word_pr231 import PROGRAMS as WORDS, reference, verify_footprint

SCOPE = "bounded_counter_increment_before_split_load_final_response"
ENABLE = 0x32001073  # CSRRW x0,mcountinhibit,x0
TARGET = 0x120
PROGRAMS = {f"split_counter_{mode}_{phase}": (word, *WORDS["word_offset_3"])
            for mode, word in (("enabled", ENABLE), ("inhibited", NOP)) for phase in LATENCY}


def verify_counter_transition(previous, current, previous_id):
    assert previous[2] == current[1] and previous[5] == current[4]
    assert current[3] == int(bool(previous_id[-1] & 0x20))


def verify(log, name, words, stalled):
    if words != PROGRAMS[name]:
        raise ValueError(f"unrecognized firmware for {name}")
    enabled = words[0] == ENABLE
    phase = name.rsplit("_", 1)[-1]
    bus, events, counter = [], [], []
    for line in log.splitlines():
        if line.startswith("CPU_ID_EVENT "):
            _, cycle, *fields = line.split()
            events.append([int(cycle), *[int(v, 16) for v in fields]])
        elif line.startswith("CPU_MINSTRET "):
            counter.append(parse_sample(line))
        elif not line.startswith("CPU_MEM_DATA "):
            bus.append(line)
    evidence = verify_footprint("\n".join(bus), words, stalled, 3, reference(3), ((8, 4),), 2,
                                memory_size=0, load_response_delays=[*LATENCY[phase], 1, 1], expect_data_wait=True)
    state_edges = [int(line.split()[1]) for line in bus if line.startswith("CPU_STATE ")]
    assert state_edges == [r[0] for r in counter] == [r[0] for r in events]
    assert counter[0][1] == 1 and counter[0][3:5] == [0, 0]
    for row in counter:
        _, inhibit, after_inhibit, event, before, after, addr, write, _, _ = row
        assert {inhibit, after_inhibit, event, write} <= {0, 1}
        assert after == counter_step(before, inhibit, event)
        assert not (write and addr in (0xB02, 0xB82))
    for prev, after, previous_id in zip(counter[:-1], counter[1:], events[:-1], strict=True):
        verify_counter_transition(prev, after, previous_id)
    changes = [r for r in counter if r[1] != r[2]]
    assert len(changes) == int(enabled)
    if enabled:
        assert changes[0][1:3] == [1, 0] and changes[0][6:8] == [0x320, 1]
    else:
        assert all(r[4:6] == [0, 0] for r in counter)
    target, = [r for r in events if r[1] == TARGET and decode_inputs(r[3])[:2] == (1, 1)]
    assert target[2] == words[8] and target[4] & 0x30 == 0x30
    access, = evidence["split_accesses"]
    assert [access["id_cycle"], access["pc"], access["word"]] == target[:3]
    increment, = [r for r in counter if r[0] == target[0] + 1]
    first, final = access["beats"]
    assert increment[3] == 1 and (increment[5] - increment[4]) == int(enabled)
    assert increment[0] <= first["grant_cycle"] < final["response_cycle"]
    assert first["grant_cycle"] - increment[0] == int(stalled)
    return {**evidence, "counter_enabled": enabled, "id_events": events, "counter_samples": counter,
            "target_timeline": {"admission": target[0], "counter_edge": increment[0],
                                "first_response": first["response_cycle"], "final_response": final["response_cycle"],
                                "delta": increment[5] - increment[4]}}
