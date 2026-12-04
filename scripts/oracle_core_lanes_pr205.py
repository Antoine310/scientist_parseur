"""RV32I byte-addressed oracle for naturally aligned subword accesses."""
from scripts.oracle_core_boot_pr203 import signed


def program(byte_offset, half_offset):
    def store(reg, offset, funct3):
        return (offset >> 5) << 25 | reg << 20 | 1 << 15 | funct3 << 12 | (offset & 31) << 7 | 0x23

    def load(reg, offset, funct3):
        return offset << 20 | 1 << 15 | funct3 << 12 | reg << 7 | 0x03

    return (
        0x04000093,  # addi x1,x0,64
        0xF8000113,  # addi x2,x0,-128
        0x12300193,  # addi x3,x0,291
        store(3, 0, 2),
        store(2, byte_offset, 0),
        load(4, byte_offset, 4),
        load(5, byte_offset, 0),
        store(4, 4, 2),
        store(5, 8, 2),
        0xFFE00313,  # addi x6,x0,-2
        store(6, half_offset, 1),
        load(7, half_offset, 5),
        load(8, half_offset, 1),
        load(9, 0, 2),
        store(7, 12, 2),
        store(8, 16, 2),
        store(9, 24, 2),
        0x0000006F,
    )


PROGRAMS = {"byte1_half2": program(1, 2), "byte3_half0": program(3, 0)}


def interpret(words):
    registers = [0] * 32
    data = bytearray(256)
    operations = []
    for i, word in enumerate(words):
        opcode, funct3 = word & 127, word >> 12 & 7
        rd, a, b = word >> 7 & 31, word >> 15 & 31, word >> 20 & 31
        if (opcode, funct3) == (0x13, 0):
            registers[rd] = (registers[a] + signed(word >> 20, 12)) & 0xFFFFFFFF
        elif opcode in (0x03, 0x23):
            loading = opcode == 0x03
            widths = {0: 1, 1: 2, 2: 4, 4: 1, 5: 2} if loading else {0: 1, 1: 2, 2: 4}
            if funct3 not in widths:
                raise ValueError("unsupported subword operation")
            width = widths[funct3]
            immediate = word >> 20 if loading else (word >> 25 << 5) | rd
            address = (registers[a] + signed(immediate, 12)) & 0xFFFFFFFF
            if address % width or address + width > len(data):
                raise ValueError("out of range or unnatural alignment")
            lane = address % 4
            enable = ((1 << width) - 1) << lane
            if loading:
                value = int.from_bytes(data[address:address + width], "little")
                registers[rd] = (signed(value, width * 8) if funct3 < 4 else value) & 0xFFFFFFFF
                word_start = address - lane
                bus = int.from_bytes(data[word_start:word_start + 4], "little")
            else:
                value = registers[b] & ((1 << (width * 8)) - 1)
                data[address:address + width] = value.to_bytes(width, "little")
                bus = value << (lane * 8)
            operations.append(("load" if loading else "store", address, bus, enable))
        elif word == 0x0000006F and i == len(words) - 1:
            return operations
        else:
            raise ValueError(f"instruction outside oracle domain: {word:08x}")
        registers[0] = 0
    raise ValueError("missing terminal jal")
