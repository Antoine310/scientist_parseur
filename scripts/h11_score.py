"""Evaluator only. Never import from retrieval or transport."""
import json
from pathlib import Path
import re

from rtlprep.native_ledger import require
from scripts.oracle_evidence_representation import parse_json

BASE = Path(__file__).resolve().parents[1]/"benchmarks/h11"


def keys(root):
    questions, answers = [json.loads((BASE/f"{name}.json").read_bytes())
                          for name in ("questions", "oracle")]
    require(len(questions) == len(answers) == 12, "population")
    for (net, sink, _), (out, inp, values, a, b, module, c) in zip(questions, answers):
        top = (root/"core/cva6.sv").read_text().splitlines()
        for port, line in ((out, a), (inp, b)):
            require(f".{port}({net})" in "".join(top[line-1].split()), "binding")
        require(next(s.split()[1] for s in reversed(top[:b])
                     if re.match(r"^\s*\)\s+\w+\s*\(", s)) == sink, "sink")
        file = f"core/{module}.sv"
        statement = (root/file).read_text().splitlines()[c-1]
        require(re.search(rf"\b{out}\s*<?=([^=]|$)", statement), "write")
        yield dict(ports=[out, inp], values=values,
                   citations=[f"core/cva6.sv:{a}", f"core/cva6.sv:{b}", f"{file}:{c}"])


def grade(raw, key):
    result = dict(valid=False, value=False, mechanism=False, citations=False,
                  functional=False, exact=False)
    try:
        x = parse_json(raw)
    except (ValueError, RecursionError):
        return result
    if not (type(x) is dict and x.keys() == key.keys()
            and all(type(v) is list for v in x.values())
            and all(type(n) is int for n in x["values"])
            and all(type(s) is str for s in x["ports"] + x["citations"])
            and len(set(x["citations"])) == len(x["citations"])):
        return result
    v = x["values"] == key["values"]
    m = x["ports"] == key["ports"]
    c = set(x["citations"]) == set(key["citations"])
    return dict(valid=True, value=v, mechanism=m, citations=c, functional=v and m,
                exact=v and m and c)
