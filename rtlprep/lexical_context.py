"""Lossless space-delimited token columns and an optional bounded ASCII transport."""
from hashlib import sha256
import json

from .native_ledger import require
from .operator_lookup import encode


def words(row: list):
    require(type(row) is list and all(type(v) is str for v in row), "invalid tokens")
    return " ".join(row) if row and all(len(w.split()) == 1 and w == w.strip() for w in row) else row


def compact(data: bytes) -> bytes:
    """Input is one canonical shared control message, never a partial frame."""
    require(0 < len(data) <= 16*1024**2, "message limit")
    obj = json.loads(data)
    require(encode(obj) == data and set(obj) == {"meta", "columns", "path", "action", "writes",
                                                 "actions", "guards"}, "expected shared controls")
    obj["words"] = "tokens: split on space, arrays literal"
    for entry in obj["guards"]:
        entry[1] = words(entry[1])
        entry[2] = [words(r) for r in entry[2]]
    for record in obj["writes"]:
        record[2], record[4] = words(record[2]), words(record[4])
    for action in obj["actions"]:
        action[2] = words(action[2])
    return encode(obj)


def pages(raw: bytes, count, limit=4096):
    """Emit contiguous slices, charging the wrapper. No assumption of monotone BPE length."""
    require(type(limit) is int and 0 < limit <= 2**20 and raw.isascii() and 0 < len(raw) <= 16*1024**2,
            "invalid page limit or encoding")
    pin = sha256(raw).hexdigest()
    start, number = 0, 0
    while start < len(raw):
        require(number < 10000, "page count limit")
        width = min(len(raw)-start, limit*4)
        while True:
            end = start+width
            frame = encode(dict(sha256=pin, page=number, start=start, bytes=len(raw),
                                fragment=raw[start:end].decode("ascii"),
                                stop="end" if end == len(raw) else "more"))
            measured = count(frame)
            require(type(measured) is int and measured > 0, "counter failure")
            if measured <= limit:
                break
            require(width > 1, "budget below envelope")
            width = max(1, min(width-1, width*limit*95//(100*measured)))
        yield frame
        start, number = end, number+1
