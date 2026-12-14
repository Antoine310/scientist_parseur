"""Reversible presentation of a trusted native page, including refusal evidence."""
from typing import Any

from .native_delivery import MAX_REPLY
from .native_ledger import require
from .operator_lookup import encode

LEGEND = ("files maps each index to [path, SHA256]. Split string lhs/rhs on ASCII space "
          "for exact lexical tokens. Arrays already contain tokens.")


def compact(page: dict[str, Any]) -> dict[str, Any]:
    result = page.copy()
    checksums = result.pop("checksums")
    require(set(checksums) == set(page["files"].values()), "unpaired checksums")
    result["files"] = {k: [v, checksums[v]] for k, v in page["files"].items()}
    result["items"] = [dict(row) for row in page["items"]]
    for row in result["items"]:
        for key in ("lhs", "rhs"):
            if key in row:
                words = row[key]
                require(isinstance(words, list), "expected token array")
                if words and all(w and " " not in w for w in words):
                    row[key] = " ".join(words)
    require(len(encode(result)) <= MAX_REPLY, "response budget")
    return result


def expand(page: dict[str, Any]) -> dict[str, Any]:
    files = {k: path for k, (path, _) in page["files"].items()}
    checksums = dict(page["files"].values())
    rows = [dict(row) for row in page["items"]]
    for row in rows:
        for key in ("lhs", "rhs"):
            if isinstance(row.get(key), str):
                row[key] = row[key].split(" ")
    result = dict(page, files=files, checksums=checksums, items=rows)
    require(compact(result) == page, "noncanonical compact page")
    return result
