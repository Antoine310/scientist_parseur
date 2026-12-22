"""Consume H23 fields only. This module has no imports from the project or a frontend."""
from collections import defaultdict


def read(request: dict) -> dict:
    files = request["files"]
    if len(set(files)) != len(files):
        raise ValueError("ambiguous file")
    streams = [{} for _ in files]
    cuts = defaultdict(set)
    for kind, word, origin, addr, _ in request["tokens"]:
        if origin in ("empty", "macro"):
            continue
        if origin != "file" or not word:
            raise ValueError("token origin")
        f, pos = addr
        if not (0 <= f < len(files) and pos >= 0):
            raise ValueError("token address")
        row = [pos, word, kind, None, None]
        if streams[f].setdefault(pos, row) != row:
            raise ValueError("conflicting physical readings")

    for f, pos, line, col, kind, word, inside, _, _, directives in request.get("physical", []):
        if not (0 <= f < len(files) and pos >= 0 and word and line > 0 and col > 0):
            raise ValueError("bad raw address")
        if pos in streams[f]:
            raise ValueError("ambiguous raw start")
        if len(inside) > 1:
            raise ValueError("ambiguous container")
        for parent_kind, start, end in inside:
            parent = streams[f].get(start)
            if not parent or parent[2] != parent_kind or pos <= start:
                raise ValueError("missing container")
            raw = parent[1].encode()
            if end != start + len(raw) or not raw.startswith(word.encode(), pos-start):
                raise ValueError("wrong fragment")
            cuts[f, start].add(pos)
        if not inside and not any(a <= pos and pos + len(word.encode()) <= b for _, a, b in directives):
            raise ValueError("no raw interval")
        streams[f][pos] = [pos, word, kind, line, col]

    for (f, start), offsets in cuts.items():
        row = streams[f][start]
        cursor = min(offsets)
        joined = row[1].encode()[:cursor-start]
        for offset in sorted(offsets):
            if offset != cursor:
                raise ValueError("noncontiguous raw split")
            cursor += len(streams[f][offset][1].encode())
        if cursor != start + len(row[1].encode()):
            raise ValueError("incomplete raw split")
        row[1], row[2] = joined.decode(), None

    answers = []
    for name, stream in zip(files, streams):
        rows = [stream[p] for p in sorted(stream)]
        if any(a[0]+len(a[1].encode()) > b[0] for a, b in zip(rows, rows[1:])):
            raise ValueError("overlapping readings")
        answers.append(dict(file=name, rows=rows))
    return dict(files=answers)
