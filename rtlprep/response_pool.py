"""One offline context of trusted JSON responses, with non-recursive references."""
from collections import Counter
from hashlib import sha256
import json

from .native_ledger import require
from .operator_lookup import encode


def pack(answers: list[dict]) -> dict:
    """Preserve list order and multiplicity. Values are identical by JSON bytes."""
    require(isinstance(answers, list) and answers and all(isinstance(a, dict) for a in answers),
            "expected responses")
    counts = Counter()

    def scan(value):
        if isinstance(value, dict):
            require("$ref" not in value and all(isinstance(k, str) for k in value), "reserved key")
            for child in value.values():
                scan(child)
        elif isinstance(value, list):
            for child in value:
                scan(child)
        else:
            require(value is None or type(value) in (str, bool, int), "unsupported scalar")
        raw = encode(value)
        if len(raw) >= 64:
            counts[raw] += 1

    def replace(value, refs):
        raw = encode(value)
        if raw in refs:
            if isinstance(refs, Counter):
                refs[raw] += 1
                return value
            return {"$ref": refs[raw]}
        if isinstance(value, dict):
            return {k: replace(v, refs) for k, v in value.items()}
        if isinstance(value, list):
            return [replace(v, refs) for v in value]
        return value

    for answer in answers:
        scan(answer)
    # A repeated parent may hide all uses of a repeated child.
    exposed = Counter({k: 0 for k, n in counts.items() if n > 1})
    for answer in answers:
        replace(answer, exposed)
    keys = sorted(k for k, n in exposed.items() if n > 1)
    refs = {k: i for i, k in enumerate(keys)}
    return dict(format="response_pool_v1", sha256=sha256(encode(answers)).hexdigest(),
                legend="Replace each $ref object with pool[index] (zero based). Preserve order.",
                pool=[json.loads(k) for k in keys], answers=[replace(a, refs) for a in answers])
