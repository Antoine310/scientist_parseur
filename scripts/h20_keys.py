"""Manual binary specifications and line references. No dependency on RTLPrep or fixtures."""

VECTORS = (0x0B, 0x54, 0x92, 0xC1)


def key(family, flip, word):
    selector, bit0, bit1, bit2, a, b = (word >> i & m for i, m in
                                        ((6, 3), (2, 1), (3, 1), (4, 1), (1, 1), (0, 1)))
    if family == "mux":
        return [(a ^ flip, 6), (bit0, 7), (a ^ flip, 6), (b, 8)][selector]
    if family == "order":
        if a and b:
            return (bit1 if flip else bit2), 7
        if a:
            return bit1, 6+flip
        if b:
            return bit2, 7-flip
        return bit0, 5
    if family == "state":
        return (bit2 if b else a) ^ flip, 7
    if family == "wild":
        return (a ^ flip, 6) if selector >= 2 else (b, 7)
    raise ValueError(family)
