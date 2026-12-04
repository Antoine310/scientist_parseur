"""Restricted RV32I/Zicsr M-mode trap oracle for the directed core fixture."""
from scripts.oracle_core_boot_pr203 import BOOT, NOP, signed, verify_transcript

HANDLER = 0x200
MTVEC, MEPC, MCAUSE = 0x305, 0x341, 0x342
MSTATUS, MIE = 0x300, 0x304
ECALL, MRET, WFI, TERMINAL_JAL = 0x00000073, 0x30200073, 0x10500073, 0x0000006F
ROM_WORDS = 128

SETUP = (0x20000093, 0x30509073, 0x04000113, 0x01100193)
FINISH = (0x00518193, 0x00312223, TERMINAL_JAL)
HANDLER_WORDS = (0x34202273, 0x00412023, 0x341022F3, 0x00512423,
                 0x00428293, 0x34129073, MRET)
FLUSH = [[5, 8], [8, 9], [9, 5]]
RETURN = [[5, 8], [8, 9], [9, 10], [10, 5]]


def image(trap_instruction):
    head = SETUP + (trap_instruction,) + FINISH
    words = head + (NOP,) * ((HANDLER - BOOT) // 4 - len(head)) + HANDLER_WORDS
    return words + (NOP,) * (ROM_WORDS - len(words))


PROGRAMS = {"ecall": image(ECALL), "nop_control": image(NOP)}


def interpret(words, *, irq_at=None, terminal_pc=BOOT + 4 * (len(SETUP) + len(FINISH))):
    registers = [0] * 32
    csrs = {MTVEC: HANDLER, MEPC: 0, MCAUSE: 0}
    if irq_at is not None:
        csrs.update({MSTATUS: 0, MIE: 0})
    stores, exceptions, returns, modeled_pcs, controller_tail = [], [], [], set(), []
    pc, in_handler, irq_seen = BOOT, False, False
    for _ in range(64):
        index, offset = divmod(pc - BOOT, 4)
        if offset or not 0 <= index < len(words):
            raise ValueError(f"PC outside trap fixture: {pc:#x}")
        word = words[index]
        modeled_pcs.add(pc)
        if pc == irq_at and not irq_seen:
            irq_seen = True
            if csrs[MSTATUS] & 8 and csrs[MIE] & 0x800:
                csrs[MEPC], csrs[MCAUSE] = pc, 0x8000000B
                csrs[MSTATUS] &= ~8
                pc = csrs[MTVEC]
                exceptions.append({"pc": csrs[MEPC], "cause": csrs[MCAUSE], "handler": pc})
                in_handler = True
                continue
        opcode, funct3 = word & 127, word >> 12 & 7
        rd, a, b = word >> 7 & 31, word >> 15 & 31, word >> 20 & 31
        next_pc = pc + 4
        if (opcode, funct3) == (0x13, 0):
            registers[rd] = (registers[a] + signed(word >> 20, 12)) & 0xFFFFFFFF
        elif opcode == 0x37 and irq_at is not None:
            registers[rd] = word & 0xFFFFF000
        elif word == WFI and irq_at == pc + 4 and csrs[MIE] & 0x800:
            # The IRQ environment wakes the already sleeping pinned core.
            controller_tail.extend([[5, 8], [8, 9], [9, 3], [3, 2], [2, 4], [4, 5]])
        elif (opcode, funct3) == (0x23, 2):
            address = (registers[a] + signed((word >> 25 << 5) | rd, 12)) & 0xFFFFFFFF
            if address % 4 or address >= 256:
                raise ValueError("store outside aligned fixture data memory")
            stores.append(("store", address, registers[b], 15))
        elif word == ECALL and not in_handler:
            csrs[MEPC], csrs[MCAUSE] = pc, 11
            next_pc = csrs[MTVEC]
            exceptions.append({"pc": pc, "cause": csrs[MCAUSE], "handler": next_pc})
            controller_tail.extend(FLUSH)
            in_handler = True
        elif word == MRET and in_handler:
            next_pc = csrs[MEPC]
            returns.append({"handler_pc": pc, "resume_pc": next_pc})
            controller_tail.extend(RETURN)
            in_handler = False
            if irq_at is not None:
                csrs[MSTATUS] |= 8
        elif opcode == 0x73 and word >> 20 in csrs and (
            funct3 == 1 or (funct3 == 2 and (a == 0 or word >> 20 == MSTATUS))
        ):
            csr = word >> 20
            # MIE is exempt from the controller's status-CSR flush.
            if csr != MIE:
                controller_tail.extend(FLUSH)
            previous = registers[a]
            registers[rd] = csrs[csr]
            if funct3 == 1:
                if csr == MIE and previous == 0x800:
                    csrs[csr] = previous
                elif csr in (MTVEC, MEPC) and previous % 4 == 0 and (csr != MTVEC or previous == HANDLER):
                    csrs[csr] = previous
                else:
                    raise ValueError("CSR write outside restricted trap profile")
            elif csr == MSTATUS:
                if previous not in (0, 8):
                    raise ValueError("mstatus write outside IRQ fixture")
                csrs[csr] |= previous
        elif word == TERMINAL_JAL and pc == terminal_pc and not in_handler:
            return {"stores": stores, "exceptions": exceptions, "returns": returns, "modeled_pcs": modeled_pcs,
                    "controller_tail": controller_tail}
        else:
            raise ValueError(f"instruction outside trap oracle at {pc:#x}: {word:08x}")
        registers[0] = 0
        pc = next_pc
    raise ValueError("terminal instruction not reached within trap oracle budget")


def verify(log, words, stalled):
    oracle = interpret(words)
    evidence = verify_transcript(log, words, stalled, data_transactions=oracle["stores"],
                                 expected_fetch=oracle["modeled_pcs"], rom_words=ROM_WORDS)
    responses, stores, changes = [], {}, []
    for line in log.splitlines():
        if line.startswith("CPU_IF_RESPONSE "):
            _, cycle, address, _ = line.split()
            responses.append((int(cycle), int(address, 16)))
        elif line.startswith("CPU_STORE "):
            _, cycle, address, _, _ = line.split()
            stores[int(address, 16)] = int(cycle)
        elif line.startswith("CPU_STATE "):
            _, _, old, _, new = line.split()
            if old != new:
                changes.append([int(old), int(new)])
    if oracle["exceptions"]:
        trap, = oracle["exceptions"]
        resumed, = oracle["returns"]
        assert any(cycle < stores[0x40] and address == trap["handler"] for cycle, address in responses)
        assert any(stores[0x48] < cycle < stores[0x44] and address == resumed["resume_pc"]
                   for cycle, address in responses)
    else:
        assert all(address < HANDLER for _, address in responses)
    assert changes[3:] == oracle["controller_tail"]
    return {**evidence, "reference_exceptions": oracle["exceptions"], "reference_returns": oracle["returns"],
            "observed_state_changes": changes}
