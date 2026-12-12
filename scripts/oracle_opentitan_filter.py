"""Independent consecutive-sample model for the synchronous OpenTitan filter."""
from rtlprep.evidence_catalog import require

WINDOWS = (2, 3, 4)
REVISION = "fc1fb41c808f8d22a992c6e6240264126e4af788"
SOURCE = "hw/ip/prim/rtl/prim_filter.sv"
PINS = {SOURCE: "9878e5a861a6f789b6b164796d660ee1d8f93c42",
        "LICENSE": "d645695673349e3947e8e5ae42332d0ac3164cd7"}


def vectors(window):
    rows = []
    width = window + 2
    for alternating in (False, True):
        for word in range(1 << width):
            rows.append((0, 1, 0))
            rows.extend((1, int(not alternating or i % 2 == 0), (word >> i) & 1)
                        for i in range(width))
    rows += [(0, 1, 0), *([(1, 0, 1)] * window), *([(1, 1, 0)] * window)]
    return rows


def samples(inputs, window):
    old, candidate, count = 0, 0, window
    for reset_n, enabled, value in inputs:
        if not reset_n:
            old, candidate, count = 0, 0, window
        before = old if enabled else value
        if reset_n:
            count = min(window, count + 1) if value == candidate else 1
            candidate = value
            if count == window:
                old = value
        yield before, old if enabled else value


def verify(log, inputs, window):
    records = [line.split() for line in log.splitlines() if line.startswith(("FILTER ", "FILTER_DONE "))]
    require(len(records) == len(inputs) + 1 and records[-1] == ["FILTER_DONE", str(len(inputs))],
            "filter trace population")
    transitions = bypass = reset = 0
    for i, (row, drive, expected) in enumerate(zip(records[:-1], inputs, samples(inputs, window), strict=True)):
        require(len(row) == 7 and row[:2] == ["FILTER", str(i)], "filter sample identity")
        require(tuple(map(int, row[2:5])) == drive, "filter input association")
        observed = tuple(map(int, row[5:]))
        require(observed == expected, "filter port sample does not match the consecutive-sample model")
        reset += not drive[0]
        bypass += not drive[1]
        transitions += observed[0] != observed[1]
    return {"vectors": len(inputs), "observations": 2 * len(inputs), "reset_vectors": reset,
            "bypass_vectors": bypass, "observed_output_transitions": transitions}


def negative_control(log, inputs, window):
    records = log.splitlines()
    index = next(i for i, row in enumerate(records) if row.startswith("FILTER "))
    values = records[index].split()
    values[-1] = str(1 - int(values[-1]))
    records[index] = " ".join(values)
    try:
        verify("\n".join(records), inputs, window)
    except ValueError as exc:
        require("filter port sample" in str(exc), "filter mutation refused at wrong stage")
        return "incorrect_output_refused"
    raise ValueError("Perturbed filter output accepted")
