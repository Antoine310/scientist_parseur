"""Frozen anchor check. Human-readable answers are graded separately."""
import json
import re

from rtlprep.native_ledger import require
from scripts.h13_messages import BASE, FILES
from scripts.oracle_evidence_representation import parse_json


def allowed(spec):
    result = set()
    for part in spec.split():
        name, start, end = re.fullmatch(r"([SIO])(\d+)(?:-(\d+))?", part).groups()
        require(0 < int(start) <= int(end or start), "bad range")
        result.update(f"{name}:{k}" for k in range(int(start), int(end or start)+1))
    return result


def rubric():
    return [[allowed(span) for _, span in row]
            for row in json.loads((BASE/"rubric.json").read_bytes())]


def visible(files, mode, keep):
    return {f"{code}:{n}" for code, path in FILES.items()
            for n in (range(1, len(files[path])+1) if mode == "A" else keep.get(path, set()))}


def parse(raw):
    try:
        answer = parse_json(raw)
    except (ValueError, RecursionError):
        return None
    if type(answer) is not dict or set(answer) != {"facts", "refs"}:
        return None
    if any(type(v) is not list or len(v) != 3 or
           not all(x is None or (type(x) is str and x.strip()) for x in v)
           for v in answer.values()):
        return None
    return answer


def citations(answer, targets, delivered):
    if answer is None:
        return [False]*3
    return [ref in group and ref in delivered for ref, group in zip(answer["refs"], targets, strict=True)]
