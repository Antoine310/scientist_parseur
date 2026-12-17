"""Independent reader for trusted offline response_pool_v1 contexts."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json

from .native_ledger import require


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()


def rebuild(packet: dict, expected_digest: str) -> list[dict]:
    """The caller supplies a trusted digest of the original answer list."""
    require(isinstance(packet, dict) and set(packet) == {
        "format", "sha256", "legend", "pool", "answers"}, "packet shape")
    require(packet["format"] == "response_pool_v1" and packet["sha256"] == expected_digest,
            "foreign packet")
    require(packet["legend"] == "Replace each $ref object with pool[index] (zero based). Preserve order.",
            "wrong legend")
    pool = packet["pool"]
    rows = packet["answers"]
    require(type(pool) is list and type(rows) is list and rows, "bad tables")
    used = Counter()

    def visit(value, literal=False):
        if type(value) is list:
            return [visit(x, literal) for x in value]
        if type(value) is dict:
            if "$ref" in value:
                index = value["$ref"]
                require(not literal and len(value) == 1 and type(index) is int
                        and 0 <= index < len(pool), "invalid reference")
                used[index] += 1
                return deepcopy(pool[index])
            require(all(type(k) is str for k in value), "non-string key")
            return {k: visit(v, literal) for k, v in value.items()}
        require(value is None or type(value) in (str, bool, int), "invalid scalar")
        return value

    visit(pool, True)
    keys = [canonical(x) for x in pool]
    require(keys == sorted(set(keys)) and all(len(k) >= 64 for k in keys), "invalid dictionary")
    result = visit(rows)
    require(all(type(r) is dict for r in result), "invalid answer")
    require(all(used[i] >= 2 for i in range(len(pool))), "orphan or singleton")
    require(sha256(canonical(result)).hexdigest() == expected_digest, "answer drift")
    return result
