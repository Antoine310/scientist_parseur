"""One process at a time. Share repeated actions and only the guards needed by the selection."""
from hashlib import sha256
import json

from .native_ledger import require
from .operator_lookup import encode


class ProcessContext:
    """Trusted normalized compiler receipts, indexed once. No probing or loading source files."""

    def __init__(self, record: dict):
        self.meta = record["meta"]
        self.rows = {}
        self.actions = None
        for row in record["writes"]:
            slot, _, _, _, _, _, actions = row
            require(type(slot) is int and slot >= 0 and slot not in self.rows and type(actions) is list,
                    "invalid or duplicate slot")
            if self.actions is None:
                self.actions = actions
            require(encode(actions) == encode(self.actions), "inconsistent process actions")
            self.rows[slot] = row[:-1]
        require(self.rows and list(self.rows) == sorted(self.rows), "invalid write order")

    def read(self, slot: int | None = None, *, share=True, max_bytes=16*1024**2) -> bytes:
        """Return one complete payload. A too-small budget never produces a truncated success."""
        require(slot is None or type(slot) is int and slot in self.rows, "unknown slot")
        require(type(share) is bool and type(max_bytes) is int and 0 < max_bytes <= 16*1024**2, "budget")
        ids, guards = {}, []

        def project(row):
            if not share:
                return row
            trail = []
            for at, role, header, labels in row[-1]:
                item = [at, header, labels]
                key = encode(item)
                if key not in ids:
                    ids[key] = len(guards)
                    guards.append(item)
                trail.append([ids[key], role])
            return [*row[:-1], trail]

        chosen = self.rows.values() if slot is None else [self.rows[slot]]
        response = dict(meta=dict(self.meta, selected=slot if slot is not None else "all",
                                  total_writes=len(self.rows)),
                        columns="slot op_at lhs op rhs path", action="kind at words path",
                        path="at role header labels", writes=[project(r) for r in chosen],
                        actions=[project(a) for a in self.actions])
        if share:
            response.update(path="guards[index0] role | guards=at header labels", guards=guards)
        data = encode(response)
        require(len(data) <= max_bytes, "context exceeds budget")
        return data


def open_process(data: bytes, pin: str, owner: str, process: int) -> ProcessContext:
    """Open one known process in a verified catalogue without reading the whole RTL."""
    require(len(data) <= 64*1024**2 and sha256(data).hexdigest() == pin, "foreign catalogue")
    require(type(owner) is str and type(process) is int, "invalid key")
    blocks = json.loads(data)
    require(encode(blocks) == data, "noncanonical catalogue")
    matches = [r for r in blocks if (r["meta"]["instance"], r["meta"]["process"]) == (owner, process)]
    require(len(matches) == 1, "unknown or ambiguous process")
    return ProcessContext(matches[0])
