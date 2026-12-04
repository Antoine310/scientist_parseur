"""Bounded RV32I reference for word memory and a conditional branch."""
from scripts.oracle_core_boot_pr203 import BOOT, signed

COMMON = (0x04000093, 0xFF900113, 0x0020A023, 0x0000A183)
TAIL = (0x00418463, 0x06200293, 0x01128293, 0x0050A223, 0x0000006F)
PROGRAMS = {
    "branch_taken": COMMON + (0xFF900213,) + TAIL,
    "branch_not_taken": COMMON + (0xFFA00213,) + TAIL,
}


def interpret(words):
    registers = [0] * 32
    data = {}
    operations, branches = [], []
    pc = BOOT
    for _ in range(64):
        index, offset = divmod(pc - BOOT, 4)
        if offset or not 0 <= index < len(words):
            raise ValueError(f"PC outside program: {pc:#x}")
        word = words[index]
        opcode, funct3 = word & 127, word >> 12 & 7
        rd, a, b = word >> 7 & 31, word >> 15 & 31, word >> 20 & 31
        next_pc = pc + 4
        if (opcode, funct3) == (0x13, 0):
            registers[rd] = (registers[a] + signed(word >> 20, 12)) & 0xFFFFFFFF
        elif (opcode, funct3) in ((0x03, 2), (0x23, 2)):
            loading = opcode == 0x03
            immediate = word >> 20 if loading else ((word >> 25 << 5) | rd)
            address = (registers[a] + signed(immediate, 12)) & 0xFFFFFFFF
            if address % 4 or address >= 256:
                raise ValueError("outside aligned word-memory domain")
            if loading:
                value = data.get(address, 0)
                registers[rd] = value
            else:
                value = registers[b]
                data[address] = value
            operations.append(("load" if loading else "store", address, value, 15))
        elif opcode == 0x63 and funct3 in (0, 1):
            encoded = ((word >> 31) << 12) | ((word >> 7 & 1) << 11) | ((word >> 25 & 63) << 5) | ((word >> 8 & 15) << 1)
            taken = (registers[a] == registers[b]) == (funct3 == 0)
            next_pc = pc + signed(encoded, 13) if taken else next_pc
            branches.append({"source_pc": pc, "taken": taken, "next_pc": next_pc})
        elif word == 0x0000006F and index == len(words) - 1:
            return operations, branches
        else:
            raise ValueError(f"instruction outside oracle domain: {word:08x}")
        registers[0] = 0
        pc = next_pc
    raise ValueError("terminal instruction not reached within reference budget")
