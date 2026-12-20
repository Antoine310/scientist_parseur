"""Public diagnostic keys. Independent of all context renderers and simulators."""
from scripts.h20_keys import VECTORS, key
from scripts.oracle_evidence_representation import parse_json


def answers():
    rows = {}

    def add(name, values, lines, alternative=()):
        rows[name] = dict(values=list(map(str, values)), lines=list(map(str, lines)),
                          alternative=list(alternative))

    for family in ("mux", "order", "state", "wild"):
        for flip in range(2):
            pairs = [key(family, flip, word) for word in VECTORS]
            add(family+str(flip), *zip(*pairs))
    add("core/cva6.sv", ["cvxif_resp_i."+field for field in
                         ("compressed_ready", "compressed_resp", "issue_ready", "issue_resp",
                          "register_ready", "result_valid", "result")], range(833, 840))
    add("core/ex_stage.sv", "0001", [420]*4)
    add("core/multiplier.sv", "111000", [101, 102, 105, 97, 108, 109])

    # The low address bits select the mask even on the realigned transaction.
    first = ["e", "22334411", "00001001", "1"]
    second = ["1", "22334411", "00001000", "1"]
    common = ["L:175", "O:102", "O:103", "O:106", "L:415"]
    add("lsu0", first+["0"], ["L:125"]+common)
    add("lsu1", second+["1"], ["L:132"]+common)
    add("lsu2", first+["0"], ["L:125"]+common, first+["1"])

    # Byte eight is the low byte of cut one. At C3 the registered read
    # samples the old word. At C4 it samples address eight again.
    low = ["88", "88", "88", "ab"]
    both = ["88", "88", "ff", "ab"]
    lines = ["S:80", "S:83", "T:55", "M:117", "M:121", "M:140", "M:151", "M:156"]
    add("sram0", low, lines)
    add("sram1", both, lines)
    add("sram2", low, lines, both)
    return rows


def review(case, raw: bytes):
    """Mechanical evidence only. Keep even a perfect match pending human review."""
    expected = answers()[case]
    try:
        if not isinstance(raw, bytes) or len(raw) > 32768:
            return dict(status="invalid")
        result = parse_json(raw.decode("utf-8"))
    except (ValueError, RecursionError):
        return dict(status="invalid")
    if (type(result) is not dict or set(result) != {*expected, "why"}
            or type(result["why"]) is not str or not result["why"].strip()
            or any(type(result[k]) is not list or any(type(s) is not str for s in result[k])
                   for k in expected)):
        return dict(status="invalid")
    observed, required = result["lines"], expected["lines"]
    extras = sorted(set(observed)-set(required))
    if case.startswith(("lsu", "sram")):
        cited = set(required) <= set(observed) and len(observed) == len(set(observed))
    else:
        cited = observed == required
    match = result["values"] == expected["values"]
    conditional = result["alternative"] == expected["alternative"]
    return dict(status="review" if match and conditional and cited else "mismatch",
                values=match, alternative=conditional, citations=cited, extra=extras)
