"""Decode the token lists and page stream without reading RTLPrep, HDL or an index."""
from hashlib import sha256
import json


def _check(test):
    if not test:
        raise ValueError("unverified lexical payload")


def _bytes(data):
    return json.dumps(data, ensure_ascii=True, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()


def assemble(pages, expected: str) -> bytes:
    """Only hand a complete, ordered context to the consumer."""
    extent, result, ended = None, bytearray(), False
    for i, raw in enumerate(pages):
        _check(i < 10000 and not ended and 0 < len(raw) <= 16*1024**2)
        row = json.loads(raw)
        _check(raw == _bytes(row) and type(row) is dict and
               set(row) == {"page", "sha256", "start", "bytes", "fragment", "stop"})
        _check(all(type(row[k]) is int for k in ("bytes", "page", "start")))
        if extent is None:
            extent = row["bytes"]
        _check(0 < extent <= 16*1024**2 and row["bytes"] == extent and row["page"] == i
               and row["sha256"] == expected and row["start"] == len(result))
        part = row["fragment"]
        _check(type(part) is str and part and part.isascii())
        result.extend(part.encode())
        _check(len(result) <= extent)
        ended = len(result) == extent
        _check(row["stop"] == ("end" if ended else "more"))
    _check(ended and sha256(result).hexdigest() == expected)
    return bytes(result)


def recover(raw: bytes, pin: str) -> bytes:
    _check(0 < len(raw) <= 16*1024**2)
    item = json.loads(raw)
    _check(_bytes(item) == raw and item.pop("words", None) == "tokens: split on space, arrays literal")

    def tokens(value):
        if type(value) is str:
            result = value.split(" ")
            _check(all(word and not any(c.isspace() for c in word) for word in result))
            return result
        _check(type(value) is list and all(type(v) is str for v in value)
               and (not value or any(not v or any(c.isspace() for c in v) for v in value)))
        return value

    for guard in item["guards"]:
        _check(type(guard) is list and len(guard) == 3 and type(guard[2]) is list)
        guard[1] = tokens(guard[1])
        guard[2] = [tokens(words) for words in guard[2]]
    for row in item["writes"]:
        _check(type(row) is list and len(row) == 6)
        row[2], row[4] = tokens(row[2]), tokens(row[4])
    for row in item["actions"]:
        _check(type(row) is list and len(row) == 4)
        row[2] = tokens(row[2])
    payload = _bytes(item)
    _check(sha256(payload).hexdigest() == pin)
    return payload
