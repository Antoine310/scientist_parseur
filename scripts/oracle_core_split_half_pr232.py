"""Join SH, LH and LHU at all byte offsets to a byte-addressed golden memory."""
from scripts.oracle_core_split_word_pr231 import byte_access, verify_footprint

SCOPE = "bounded_whole_core_split_halfword_sign_extension"
VALUES = {"negative": (0x000080B7, 0x0E508093, 0x80E5), "positive": (0x000050B7, 0xFE508093, 0x4FE5)}
PROGRAMS = {
    f"half_{name}_{offset}": (0x04000393, upper, lower, 0xFFF00113, 0x0023A023, 0x0023A223,
                              0x00139023 | (offset << 7), 0x00039183 | (offset << 20),
                              0x0003D303 | (offset << 20), 0x0003A203, 0x0043A283,
                              0x0033A823, 0x0063AA23, 0x0043AC23, 0x0053AE23, 0x6F)
    for name, (upper, lower, _) in VALUES.items() for offset in range(4)
}


def reference(offset, value):
    ram = bytearray(256)
    operations = []
    for address in (0x40, 0x44):
        byte_access(ram, operations, address, 4, 0xFFFFFFFF)
    byte_access(ram, operations, 0x40 + offset, 2, value)
    raw_signed, raw_unsigned = [byte_access(ram, operations, 0x40 + offset, 2) for _ in range(2)]
    sign_extended = int.from_bytes(raw_signed.to_bytes(2, "little"), "little", signed=True) & 0xFFFFFFFF
    low, high = [byte_access(ram, operations, address, 4) for address in (0x40, 0x44)]
    for address, word in zip((0x50, 0x54, 0x58, 0x5C), (sign_extended, raw_unsigned, low, high), strict=True):
        byte_access(ram, operations, address, 4, word)
    return operations


def verify(log, name, words, stalled):
    if words != PROGRAMS[name]:
        raise ValueError(f"unrecognized firmware for {name}")
    _, sign, offset_text = name.split("_")
    offset = int(offset_text)
    beats = 2 if offset == 3 else 1
    scopes = tuple((index, 2 + rank * beats) for rank, index in enumerate((6, 7, 8)))
    return verify_footprint(log, words, stalled, offset, reference(offset, VALUES[sign][2]),
                            scopes, beats, memory_size=1)
