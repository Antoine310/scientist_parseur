"""Reconcile WFI wake, trap acquisition and resumption at the same PC."""
from scripts.oracle_core_boot_pr203 import BOOT, NOP, verify_transcript
from scripts.oracle_core_irq_pr208 import SETUP
from scripts.oracle_core_trap_pr207 import HANDLER, MRET, ROM_WORDS, WFI, interpret
from scripts.oracle_core_wfi_pr210 import read_power

RESUME = 0x12C
ISR = (0x34202273, 0x00412023, 0x341022F3, 0x00512423, MRET)


def image(global_enabled):
    main = SETUP + ((0x00800093 if global_enabled else 0x00000093), 0x3000A073,
                    0x00100193, 0x00312623, WFI, 0x01600193, 0x00312223, 0x0000006F)
    words = main + (NOP,) * ((HANDLER - BOOT) // 4 - len(main)) + ISR
    return words + (NOP,) * (ROM_WORDS - len(words))


PROGRAMS = {"wfi_trap_enabled": image(True), "wfi_trap_global_mask": image(False)}


def verify(log, words, stalled, masked):
    oracle = interpret(words, irq_at=RESUME, terminal_pc=RESUME + 8)
    bus, power, drive = read_power(log)
    sleeping = [c for c, (sleep, *_) in power.items() if sleep]
    assert sleeping and sleeping == list(range(sleeping[0], drive))
    assert drive == sleeping[0] + 5
    evidence = verify_transcript("\n".join(bus), words, stalled, data_transactions=oracle["stores"],
                                 expected_fetch=oracle["modeled_pcs"], rom_words=ROM_WORDS,
                                 sleeping_cycles=sleeping)
    end = evidence["cycles_until_done"]
    assert sorted(power) == list(range(min(power), end + 1))
    assert power[drive] == [0, 1, 0, 1, 0, 0]
    acknowledges = [c for c, signals in power.items() if signals[-1]]
    accepted = []
    for line in log.splitlines():
        if line.startswith("CPU_IRQ_SAMPLE "):
            sample = list(map(int, line.split()[1:]))
            if sample[4]:
                accepted.append(sample)
    assert accepted == [[cycle, 1, 1, 1, 1, 11] for cycle in acknowledges]
    stores, responses, changes = {}, [], []
    for line in bus:
        fields = line.split()
        if line.startswith("CPU_STORE "):
            stores[int(fields[2], 16)] = int(fields[1])
        elif line.startswith("CPU_IF_RESPONSE "):
            responses.append((int(fields[1]), int(fields[2], 16)))
        elif line.startswith("CPU_STATE ") and fields[2] != fields[4]:
            changes.append([int(fields[2]), int(fields[4])])
    assert changes[3:] == oracle["controller_tail"]
    if masked:
        assert not acknowledges and all(not row[-2] for row in power.values())
        assert power[drive + 1] == [0, 1, 1, 1, 0, 0]
        assert all(address < HANDLER for _, address in responses)
    else:
        ack, = acknowledges
        assert ack == drive + 1 and power[ack] == [0, 1, 1, 1, 1, 1]
        assert oracle["exceptions"] == [{"pc": RESUME, "cause": 0x8000000B, "handler": HANDLER}]
        assert oracle["returns"] == [{"handler_pc": HANDLER + 16, "resume_pc": RESUME}]
        assert any(ack < cycle < stores[0x40] and address == HANDLER for cycle, address in responses)
        assert any(stores[0x48] < cycle < stores[0x44] and address == RESUME for cycle, address in responses)
    return {**evidence, "reference_exceptions": oracle["exceptions"], "reference_returns": oracle["returns"],
            "observed_state_changes": changes, "external_irq_cycle": drive, "sleep_cycles": sleeping,
            "acknowledgement_cycles": acknowledges, "observed_irq_acknowledgements": accepted}
