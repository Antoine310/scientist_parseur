"""Alternative lexical reading. Only the optional widths array describes layout."""
from bisect import bisect_right
from itertools import accumulate
import re

if __package__:
    from .h24_lexical_reader import read as baseline
else:
    from h24_lexical_reader import read as baseline

DECIMAL = re.compile(r"[0-9][0-9_]*")
EXPONENT = re.compile(r"[0-9][0-9_]*[Ee][+-]?[0-9][0-9_]*")
BASED_NAME = re.compile(r"[a-fA-FxXzZ_][a-fA-FxXzZ0-9_]*")


def raw_kind(word: str) -> str | None:
    """Classify a fragment in isolation. Never evaluate its SystemVerilog value."""
    if DECIMAL.fullmatch(word):
        return "IntegerLiteral"
    if word == "?":
        return "Question"
    if BASED_NAME.fullmatch(word):
        return "Identifier"
    if EXPONENT.fullmatch(word):
        return "RealLiteral"
    return None


def read(request: dict) -> dict:
    result = baseline(request)
    index = request.get("lines")
    if index is not None:
        if (index["schema"] != "line_widths_v1" or index["configuration_id"] != request["configuration_id"]
                or len(index["widths"]) != len(result["files"])):
            raise ValueError("foreign index")
    for f, record in enumerate(result["files"]):
        if index is not None:
            widths = index["widths"][f]
            if (not widths or any(type(n) is not int or n < 0 for n in widths)
                    or 0 in widths[:-1] or sum(widths) > 16*1024**2):
                raise ValueError("invalid widths")
            ends = list(accumulate(widths))
        for row in record["rows"]:
            offset, word, kind, line, col = row
            if index is not None:
                if offset+len(word.encode()) > ends[-1]:
                    raise ValueError("outside file")
                i = bisect_right(ends, offset)
                location = [i+1, 1 + offset - (ends[i-1] if i else 0)]
                if [line, col] != [None, None] and [line, col] != location:
                    raise ValueError("coordinate conflict")
                row[3:] = location
            # Explicit physical observations already have the raw lexical kind.
            if request["classify"] and line is None and kind in (None, "IntegerLiteral"):
                row[2] = raw_kind(word)
    return result
