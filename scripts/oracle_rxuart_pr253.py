"""Directed 8N1 wire oracle reconstructed independently of implementation state."""
BAUDS = (16, 31)


def encode_8n1(byte, *, stop=1):
    if not 0 <= byte <= 255 or stop not in (0, 1):
        raise ValueError("Invalid byte or stop")
    return [0, *((byte >> bit) & 1 for bit in range(8)), stop]


def plan(baud):
    if baud not in BAUDS:
        raise ValueError("Unsupported profile")
    wire, windows = [], {}

    def add(label, levels, *, reset=0):
        start = len(wire)
        wire.extend((reset, level) for level in levels)
        windows[label] = (start, len(wire))

    def bit_times(bits):
        return [v for bit in bits for v in [bit] * baud]

    add("reset", [1] * 8, reset=1)
    add("startup", bit_times([1] * 20))
    add("consecutive_valid", bit_times(encode_8n1(0x96) + encode_8n1(0x21) + [1] * 3))
    add("invalid_stop", bit_times(encode_8n1(0x5A, stop=0) + [1] * 20))
    add("after_frame_error", bit_times(encode_8n1(0xA7) + [1] * 3))
    add("break", bit_times([0] * 20))
    add("released", bit_times([1] * 20))
    add("after_break", bit_times(encode_8n1(0x43) + [1] * 3))
    return wire, windows


def audit(log, baud):
    wire, windows = plan(baud)
    samples = [tuple(map(int, row.split()[1:])) for row in log.splitlines() if row.startswith("SAMPLE ")]
    assert len(samples) == len(wire) and all(len(row) == 8 for row in samples)
    assert [row[0] for row in samples] == list(range(len(wire)))
    assert [row[1:3] for row in samples] == wire
    assert all(row[3] in (0, 1) and 0 <= row[4] <= 255
               and row[5] in (0, 1) and row[6] == 0 and row[7] in (0, 1) for row in samples)
    assert not any(a[3] and b[3] for a, b in zip(samples, samples[1:]))
    facts = {}
    for label, (lo, hi) in windows.items():
        rows = samples[lo:hi]
        facts[label] = {
            "writes": [[row[0] - lo, row[4]] for row in rows if row[3]],
            "framing_cycles": [row[0] - lo for row in rows if row[7]],
            "break_cycles": [row[0] - lo for row in rows if row[5]],
        }
    for label, wanted in (("reset", []), ("startup", []), ("consecutive_valid", [0x96, 0x21]),
                          ("after_frame_error", [0xA7]), ("after_break", [0x43])):
        status = facts[label]
        assert [byte for _, byte in status["writes"]] == wanted
        assert not status["framing_cycles"] and not status["break_cycles"]
    consecutive = facts["consecutive_valid"]["writes"]
    assert all(9 * baud <= cycle - i * 10 * baud < 11 * baud for i, (cycle, _) in enumerate(consecutive))
    bad = facts["invalid_stop"]
    assert bad["framing_cycles"] and not bad["break_cycles"]
    assert 9 * baud <= bad["framing_cycles"][0] < 11 * baud
    assert facts["break"]["break_cycles"] and all(c < 4 for c in facts["released"]["break_cycles"])
    # Error and break recovery writes are measured, without a suppression claim.
    return {"cycles": len(samples), "windows": facts}
