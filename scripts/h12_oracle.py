"""Independent, local binary recurrence. No retrieval or model output."""
import json
from pathlib import Path

from rtlprep.native_ledger import require
from scripts.oracle_evidence_representation import parse_json

BASE = Path(__file__).resolve().parents[1]/"benchmarks/h12"


def oracle(seq):
    pc, spec = 258, 0
    trace = []
    for flags in seq:
        f = set(flags)
        require(f <= set("PNBRMUTCFHESXD-") and len(f & set("MUT")) <= 1, "flags")
        flush = bool(f & set("MUCFESXD"))
        redirect = bool(f & set("CFS")) and not f & set("EXD")
        addr = 514 if "P" in f else pc
        choices = [
            ("D" in f, 2048, 411), ("X" in f, 1536, 394), ("E" in f, 1280, 390),
            (redirect, 1024 if "H" in f else 1028, 406),
            ("M" in f, 896, 386), ("R" in f, 768, 382),
            ("N" in f, (addr//4+1)*4, 376), ("P" in f, 514, 372), (True, pc, 367)]
        pc, line = next((v, n) for active, v, n in choices if active)
        spec = int(not flush and ("B" in f or (spec and "T" not in f)))
        kill = flush or "R" in f
        trace.append([int(flush), int(redirect), int(kill), int(kill or "P" in f), addr, pc, spec])
    return trace, [1395, 721, line, 435]


def score(raw, seq):
    expected, refs = oracle(seq)
    result = dict(valid=False, trace=False, citations=False, exact=False, cycles=0,
                  pc=False, control=False, speculation=False)
    try:
        answer = parse_json(raw)
    except (ValueError, RecursionError):
        return result
    if type(answer) is not dict or set(answer) != {"trace", "refs"}:
        return result
    rows, citations = answer["trace"], answer["refs"]
    if (type(rows) is not list or len(rows) != len(seq)
            or any(type(r) is not list or len(r) != 7 or any(type(v) is not int for v in r)
                   for r in rows) or type(citations) is not list or len(citations) != 4
            or any(type(v) is not int for v in citations)):
        return result
    pairs = list(zip(rows, expected))
    return dict(valid=True, trace=rows == expected, citations=citations == refs,
                exact=rows == expected and citations == refs, cycles=sum(a == b for a, b in pairs),
                pc=all(a[4:6] == b[4:6] for a, b in pairs),
                control=all(a[:4] == b[:4] for a, b in pairs),
                speculation=all(a[6] == b[6] for a, b in pairs))


if __name__ == "__main__":
    for key, seq in json.loads((BASE/"scenarios.json").read_bytes()):
        print(key, oracle(seq))
