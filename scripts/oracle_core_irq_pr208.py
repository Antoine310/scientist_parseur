"""M-mode external interrupt and global-mask comparison on the core fixture."""
from scripts.oracle_core_boot_pr203 import BOOT, NOP, verify_transcript
from scripts.oracle_core_trap_pr207 import HANDLER, ROM_WORDS, interpret

SPIN, RESUME = 0x128, 0x12C
SETUP = (0x20000093, 0x30509073, 0x04000113, 0x000010B7, 0x80008093, 0x30409073)
MAIN = (0x3000A073, 0x00100193, 0x00312623, 0x0000006F, 0x01600193, 0x00312223, 0x0000006F)
ISR = (0x34202273, 0x00412023, 0x341022F3, 0x00512423, 0x12C00293, 0x34129073, 0x30200073)


def image(enabled):
    head = SETUP + ((0x00800093 if enabled else 0x00000093),) + MAIN
    words = head + (NOP,) * ((HANDLER - BOOT) // 4 - len(head)) + ISR
    return words + (NOP,) * (ROM_WORDS - len(words))


PROGRAMS = {"irq_enabled": image(True), "irq_globally_masked": image(False)}


def verify(log, words, stalled, masked):
    oracle = interpret(words, irq_at=SPIN, terminal_pc=SPIN if masked else RESUME + 8)
    bus, samples, drives = [], [], []
    for line in log.splitlines():
        if line.startswith("CPU_IRQ_DRIVE "):
            drives.append(int(line.split()[1]))
        elif line.startswith("CPU_IRQ_SAMPLE "):
            samples.append(tuple(map(int, line.split()[1:])))
        else:
            bus.append(line)
    drive, = drives
    evidence = verify_transcript("\n".join(bus), words, stalled, data_transactions=oracle["stores"],
                                 expected_fetch=oracle["modeled_pcs"], rom_words=ROM_WORDS)
    outputs = [row for row in samples if row[4]]
    assert samples[0] == (drive, 1, 0, 0, 0, 0)
    assert all(line == 1 for _, line, *_ in samples)
    assert [row[0] for row in samples] == list(range(drive, drive + len(samples)))
    assert all(row[2] == 1 for row in samples[1:])
    stores, responses, changes = {}, [], []
    for line in bus:
        fields = line.split()
        if line.startswith("CPU_STORE "):
            stores[int(fields[2], 16)] = int(fields[1])
        elif line.startswith("CPU_IF_RESPONSE "):
            responses.append((int(fields[1]), int(fields[2], 16)))
        elif line.startswith("CPU_STATE ") and fields[2] != fields[4]:
            changes.append([int(fields[2]), int(fields[4])])
    assert drive == stores[0x4C] + 13
    assert changes[3:] == oracle["controller_tail"]
    if masked:
        assert not outputs and all(not row[3] for row in samples)
        assert len(samples) == 21
        assert evidence["cycles_until_done"] == drive + 20
        assert not oracle["exceptions"] and not oracle["returns"]
        assert all(address < HANDLER for _, address in responses)
    else:
        acknowledged, = outputs
        assert acknowledged[1:] == (1, 1, 1, 1, 11)
        assert acknowledged == samples[-1] and all(row[3] for row in samples[1:])
        assert any(acknowledged[0] < cycle < stores[0x40] and address == HANDLER for cycle, address in responses)
        assert any(stores[0x48] < cycle < stores[0x44] and address == RESUME for cycle, address in responses)
        assert oracle["exceptions"] == [{"pc": SPIN, "cause": 0x8000000B, "handler": HANDLER}]
        assert oracle["returns"] == [{"handler_pc": HANDLER + 24, "resume_pc": RESUME}]
    return {**evidence, "reference_exceptions": oracle["exceptions"], "reference_returns": oracle["returns"],
            "irq_drive_cycle": drive, "irq_samples": [list(r) for r in samples],
            "irq_acknowledgements": [list(r) for r in outputs], "observed_state_changes": changes}
