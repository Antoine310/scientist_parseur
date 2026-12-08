"""Reconcile the registered ID event with the inhibited architectural counter."""
from scripts.oracle_core_boot_pr203 import verify_transcript

TAIL = (0x3200B073, 0x04000113, 0x00100193, 0x00218193, 0x00318193,
        0xB0202273, 0x00412023, 0x0000006F)
PROGRAMS = {"minstret_enabled": (0x00400093,) + TAIL, "minstret_inhibited": (0x00000093,) + TAIL}


def counter_step(previous, inhibit, event):
    return (previous + int(bool(event) and not inhibit)) & 0xFFFFFFFFFFFFFFFF


def parse_sample(line):
    _, cycle, inhibit, after_inhibit, event, before, after, addr, write, read, valid = line.split()
    cycle, inhibit, after_inhibit, event, write, valid = map(int, (cycle, inhibit, after_inhibit, event, write, valid))
    before, after, addr, read = (int(value, 16) for value in (before, after, addr, read))
    return [cycle, inhibit, after_inhibit, event, before, after, addr, write, read, valid]


def verify(log, name, words, stalled):
    if words != PROGRAMS[name]:
        raise ValueError(f"unrecognized firmware for {name}")
    rows, bus, reads, result_samples = [], [], [], []
    for line in log.splitlines():
        if not line.startswith("CPU_MINSTRET "):
            bus.append(line)
            continue
        cycle, inhibit, after_inhibit, event, before, after, addr, write, read, valid = parse_sample(line)
        assert {inhibit, after_inhibit, event, write, valid} <= {0, 1}
        assert after == counter_step(before, inhibit, event)
        assert not (write and addr in (0xB02, 0xB82))
        if addr == 0xB02:
            assert read == before & 0xFFFFFFFF
            if valid:
                reads.append([cycle, read])
                if event:
                    result_samples.append([cycle, read])
        rows.append([cycle, inhibit, after_inhibit, event, before, after, addr, write, read, valid])
    assert rows and rows[0][1] == 1 and rows[0][4] == 0
    edges = [int(line.split()[1]) for line in bus if line.startswith("CPU_STATE ")]
    assert [row[0] for row in rows] == edges
    assert all(prev[2] == after[1] and prev[5] == after[4] for prev, after in zip(rows, rows[1:]))
    changes = [r for r in rows if r[1] != r[2]]
    enabled = name == "minstret_enabled"
    assert len(changes) == int(enabled)
    if enabled:
        assert changes[0][1:3] == [1, 0] and changes[0][6:8] == [0x320, 1]
    inhibited_events = sum(r[1] and r[3] for r in rows)
    counted_events = sum(not r[1] and r[3] for r in rows)
    assert inhibited_events > 0 and bool(counted_events) == enabled
    signature = 4 if enabled else 0
    assert len(result_samples) == 1 and result_samples[0] == reads[0]
    assert result_samples[0][1] == signature
    evidence = verify_transcript("\n".join(bus), words, stalled, data_transactions=[("store", 0x40, signature, 15)])
    return {**evidence, "counter_samples": rows, "csr_presentations": reads, "csr_result_samples": result_samples,
            "inhibited_events": inhibited_events, "counted_events": counted_events}
