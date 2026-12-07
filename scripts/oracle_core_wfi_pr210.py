"""Verify clock-gated sleep and local IRQ wakeup with global IRQ masking."""
from scripts.oracle_core_boot_pr203 import BOOT, verify_transcript

SETUP = (0x04000113,)
ENABLE = (0x000010B7, 0x80008093)
DISABLE = (0x00000093, 0x00000013)
TAIL = (0x30409073, 0x00100193, 0x00312623, 0x10500073, 0x01600193, 0x00312223, 0x0000006F)
PROGRAMS = {"wfi_local_enabled": SETUP + ENABLE + TAIL, "wfi_local_masked": SETUP + DISABLE + TAIL}


def read_power(log):
    bus, power, drives = [], {}, []
    for line in log.splitlines():
        if line.startswith("CPU_IRQ_DRIVE "):
            drives.append(int(line.split()[1]))
        elif line.startswith("CPU_WFI_POWER "):
            cycle, *signals = map(int, line.split()[1:])
            assert cycle not in power and len(signals) == 6 and set(signals) <= {0, 1}
            power[cycle] = signals
        elif not line.startswith("CPU_IRQ_SAMPLE "):
            bus.append(line)
    drive, = drives
    return bus, power, drive


def verify(log, words, stalled, masked):
    profile = "wfi_local_masked" if masked else "wfi_local_enabled"
    if words != PROGRAMS[profile]:
        raise ValueError(f"unrecognized firmware for {profile}")
    bus, power, drive = read_power(log)
    expected = [("store", 0x4C, 1, 15)]
    if not masked:
        expected.append(("store", 0x44, 22, 15))
    sleeping = [c for c, (sleep, *_) in power.items() if sleep]
    assert sleeping
    evidence = verify_transcript("\n".join(bus), words, stalled, data_transactions=expected,
                                 expected_fetch={BOOT + 4 * i for i in range(7 if masked else len(words))},
                                 sleeping_cycles=sleeping)
    end = evidence["cycles_until_done"]
    assert sorted(power) == list(range(min(power), end + 1))
    assert all(not qualified and not ack for *_, qualified, ack in power.values())
    assert drive == sleeping[0] + 5
    changes = []
    for line in bus:
        fields = line.split()
        if line.startswith("CPU_STATE ") and fields[2] != fields[4]:
            changes.append([int(fields[2]), int(fields[4])])
    assert changes[3:] == [[5, 8], [8, 9], [9, 3], [3, 2]] + ([] if masked else [[2, 4], [4, 5]])
    if masked:
        assert sleeping == list(range(sleeping[0], end + 1))
        assert end == drive + 20
        assert all(power[c] == [1, 1, 0, 0, 0, 0] for c in range(drive, end + 1))
    else:
        assert sleeping == list(range(sleeping[0], drive))
        assert power[drive] == [0, 1, 0, 1, 0, 0]
        assert power[drive + 1] == [0, 1, 1, 1, 0, 0]
    return {**evidence, "observed_state_changes": changes, "external_irq_cycle": drive,
            "sleep_cycles": sleeping, "power_signals": {str(c): power[c] for c in range(sleeping[0], min(end, drive + 6) + 1)}}
