"""Grade explicit autonomous answers, then measure a separate source-assisted repair."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from rtlprep.raw_anchors import lex, source_bytes
from scripts.h21_audit import load
from scripts.h24_isolation import isolated
from scripts.h24_lexical_reference import reference


# H22 profiles, H23 blocks, H23 syntax, H23 raw starts. Never pass oracle digests to the reader.
VIEWS = {
    "cv32e40p": ("50c13faf890a5e6f2d7d324e345cbb6ee866573bdd1cc44ccdde37403a4f2097",
                 "bb849ff67a395435730fe7e32a52c4bc84154a6ab888357902f589406273b72f",
                 "040a03548559e5fea44bcd1edbb58891da1c19921b64b3ad66eb4831a0d949ae",
                 "c6028243d4613e019eab8f4da0f8038e15f79dc669aa2327ca5f0397a9bc68b6"),
    "cva6-rv64": ("d0daad6f453133a1b85aa85ee14109ca46bfaa508114162c3ce77012701b5914",
                  "9dc2091d3e7c43b3b46d6d1b1ab3d133a6badd668f8a6c7325796c90f1203a4f",
                  "a4ef486586dc7f64293efa952b9c8a146df60eac8e0bc08fcd52586c3f27a5c2",
                  "b0f020598d29a16514ba4e7254497eaeda00336616aa93a97fb1f48fc89d69c1"),
}
REFERENCE = {
    "cv32e40p": "cc3df258864d63c3be78ce4ff052aedcf62bc568a2f2b39e4dd41a1190863409",
    "cva6-rv64": "066007f0474be9b97bc5789cd26be43f6452f94441d6360d197616b2dc260296",
}


def pinned(folder: Path, stem: str, number: int) -> dict:
    path = folder / f"{number}.json"
    require(564 <= number <= 567 and path.stat().st_size <= 96*1024**2, "invalid view")
    data = path.read_bytes()
    require(sha256(data).hexdigest() == VIEWS[stem][number-564], "foreign view")
    return json.loads(data)


def grade_file(expected: dict, received: list, root: Path) -> dict:
    """Hold the answer fixed. Explicit return to source is charged for all incomplete rows."""
    n = expected["size"]
    counts = Counter(source_bytes=n, expected=len(expected["rows"]), returned=len(received))
    unique = {row[0]: row for row in received}
    require(len(received) == len(unique), "duplicate answer")
    painted, mask = bytearray(n), bytearray(n)
    errors, holes = [], []
    for row in received:
        pos, word, kind, line, col = row
        require(type(pos) is int and type(word) is str and word and
                (kind is None or type(kind) is str) and
                all(x is None or type(x) is int for x in (line, col)), "answer type")
        raw = word.encode()
        end = pos+len(raw)
        require(0 <= pos < end <= n and not any(mask[pos:end]), "answer span")
        mask[pos:end] = b"\x01"*len(raw)
        painted[pos:end] = raw
    for target in expected["rows"]:
        pos = target[0]
        obtained = unique.pop(pos, None)
        counts["token_bytes"] += len(target[1].encode())
        counts["located"] += obtained is not None
        complete = True
        for i, field in enumerate(("text", "kind", "line", "column"), 1):
            value = None if obtained is None else obtained[i]
            state = "absent" if value is None else "exact" if value == target[i] else "different"
            counts[field+"_"+state] += 1
            if state != "exact":
                complete = False
                if state == "different":
                    errors.append([pos, field, target[i], value])
        counts["complete"] += complete
        if not complete:
            holes.append(target)
    counts["extra"] = len(unique)
    counts["autonomous_bytes"] = sum(mask)
    counts["source_gap_bytes"] = n-sum(mask)

    # The second pass gets actual files, not a resubmission to the isolated reader.
    raw = source_bytes(root, expected["file"], expected["sha256"])
    counts["wrong_bytes"] = sum(1 for i, bit in enumerate(mask) if bit and painted[i] != raw[i])
    for i, bit in enumerate(mask):
        if not bit:
            painted[i] = raw[i]
    counts["byte_join_exact"] = int(bytes(painted) == raw)
    if holes:
        fresh, diagnostics = lex(raw)
        require(not diagnostics, "assisted lexer")
        by_offset = {p: [p, word, kind, line, col]
                     for (line, col), (p, kind, word) in fresh.items()}
        require(all(by_offset.get(row[0]) == row for row in holes), "assisted mismatch")
        repaired = {p: by_offset[p] for p, *_ in holes}
        joined = {row[0]: row for row in received}
        joined.update(repaired)
        counts["joined_rows_exact"] = int([joined[p] for p in sorted(joined)] == expected["rows"])
    else:
        counts["joined_rows_exact"] = int(not unique)
    counts["source_rows"] = len(holes)
    counts["source_files"] = int(bool(holes or counts["source_gap_bytes"]))
    return dict(counts=dict(counts), mismatches=errors, extra=sorted(unique),
                source_keys=digest([row[0] for row in holes]), reply_sha256=digest(received))


def measure(request: dict, expected: list, root: Path, *, reader: str = "lexical") -> dict:
    answer = isolated(reader, request)["files"]
    require([r["file"] for r in answer] == [r["file"] for r in expected], "file partition")
    total = Counter()
    details = {}
    for ref, actual in zip(expected, answer):
        file = ref["file"]
        require(file not in details, "duplicate file")
        result = grade_file(ref, actual["rows"], root)
        details[file] = result
        total.update(result["counts"])
    return dict(total=dict(total), files=details, input_sha256=digest(request))


def run(reports: Path, root: Path, stem: str, folder: Path) -> dict:
    expected = reference(load(reports, stem), root)
    require(digest(expected) == REFERENCE[stem], "changed reference")
    syntax = pinned(folder, stem, 566)
    extra = pinned(folder, stem, 567)
    require(all(syntax[k] == extra[k] for k in ("population_sha256", "configuration_id"))
            and syntax["census"]["files"] == extra["files"], "inconsistent views")
    request = dict(files=syntax["census"]["files"], tokens=syntax["tokens"])
    baseline = measure(request, expected, root)
    combined = measure(dict(request, physical=extra["rows"]), expected, root)
    return dict(schema="h24_lexical_v1", configuration_id=syntax["configuration_id"],
                population_sha256=syntax["population_sha256"], reference=REFERENCE[stem],
                syntax=baseline, augmented=combined)


if __name__ == "__main__":
    reports, root, stem, folder, target = sys.argv[1:]
    result = run(Path(reports), Path(root).resolve(), stem, Path(folder))
    with Path(target).open("xb") as f:
        f.write(encode(result))
    print(stem, digest(result))
    for mode in ("syntax", "augmented"):
        print(mode, result[mode]["total"])
