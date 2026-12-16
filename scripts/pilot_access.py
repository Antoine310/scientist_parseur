"""Evaluator-only source oracle for the four public 7B bundles."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

from rtlprep.native_ledger import require

# SHA-256 of questions.json in the independently archived #416 bundles.
QUESTIONS = {
    "w4-0": "d117108a0be4e7f31fc7934e90b8f33422419fc69272cecd4721454966d98e53",
    "w4-1": "ace6bb5faf8b69b77950a9a603804afc623dcbc3d4417f787ffa3674748eb3d0",
    "w8-0": "8521a92662983a7788558f4379be0412550b6059561db434d10044bf691f7653",
    "w8-1": "7a164d7d8e3e7a547d71dcd6409b7727c12c2b18b74c9e9f4dc95f3d0c3a4164",
}


def declarations(lines: list[str], index: dict) -> None:
    expected = Counter()
    for line, names in enumerate(("clk reset load clear invert", "d q", "chosen step result"), 1):
        for name in names.split():
            match, = re.finditer(r"\b" + name + r"\b", lines[line-1])
            expected[name, (0, line, match.start()+1)] = 2 if line < 3 else 1
    require(index["files"] == ["pilot.sv"] and set(index["declarations"]) == {"pilot"}, "index scope")
    rows = index["declarations"]["pilot"]
    require(all(r["status"] == "matched" for r in rows)
            and len({r["slot"] for r in rows}) == len(rows), "index identities")
    require(Counter((r["name"], tuple(r["declaration"])) for r in rows) == expected, "index anchors")


def assignments(lines: list[str], rows: list[dict]) -> dict:
    by_line = {}
    for row in rows:
        start, end = row["span"]
        n = start[1]
        require(n in (4, 5, 6, 8, 10, 11) and n not in by_line, "assignment lines")
        source = lines[n-1]
        prefix = "  assign " if n <= 6 else source[:source.index(") ")+2]
        expression = source[len(prefix):-1]
        op = "=" if n <= 6 else "<="
        left, right = expression.split(f" {op} ")
        # Slang ends at the start of the final token, including the digit after the base.
        tokens = {4: ["invert", "?", "~", "d", ":", "d"], 5: ["chosen", "+", "1", "'b", "1"]}.get(n, [right])
        require(start == [0, n, len(prefix)+1] and end == [0, n, len(source)-len(tokens[-1])], "assignment span")
        require(row["instance"] == "pilot" and row["status"] == "physical"
                and row["family"] == "assignment" and row["operator"] == op
                and row["lhs"] == [left] and row["rhs"] == tokens and "".join(tokens) == right.replace(" ", ""), "expression")
        by_line[n] = row
    require(len(by_line) == len({r["slot"] for r in rows}) == 6, "assignment identities")
    return by_line


def paths(lines: list[str], by_line: dict, replies: list[dict], load: int) -> None:
    expected = {by_line[t[-1]]["slot"]: t for t in ((4, 5, 6), (5, 6, load))}
    for reply in replies:
        require(reply["slot"] in expected and reply["instance"] == "pilot"
                and reply["status"] == "present", "endpoint")
        triple = expected.pop(reply["slot"])
        writes = [by_line[i] for i in triple]
        require(reply["paths"] == [[w["slot"] for w in writes]]
                and sorted(reply["writes"], key=lambda w: w["span"]) == writes, "chain")
        predicates = reply["predicates"]
        guards = reply["guards"]
        if triple[-1] == 6:
            require(not predicates and not guards, "unexpected guard")
            continue
        key = str(reply["slot"])
        require(set(guards) == {key} and len(predicates) == 2, "guard scope")
        actual = []
        for slot, side in guards[key]:
            pred = predicates[str(slot)]
            n = pred["span"][0][1]
            require(n in (8, load) and pred["lines"] == [lines[n-1]]
                    and pred["span"] == [[0, n, 9]] * 2, "predicate anchor")
            actual.append((n, side))
        require(sorted(actual) == [(8, "no"), (load, "yes")], "guard polarity")
    require(not expected, "missing endpoint")


def audit(folder: Path, page: dict, replies: list[dict]) -> dict:
    variant = folder.parent.name
    questions = (folder/"questions.json").read_bytes()
    require(sha256(questions).hexdigest() == QUESTIONS[variant], "question drift")
    raw = (folder/"pilot.sv").read_bytes()
    checksum = sha256(raw).hexdigest()
    require(checksum == json.loads(questions)["source_sha256"], "source drift")
    lines = raw.decode().splitlines()
    declarations(lines, json.loads((folder/"index.json").read_bytes()))
    for response, file in [(page, "delivery.json"), *((r, "chains.json") for r in replies)]:
        require(response["snapshot_sha256"] == sha256((folder/file).read_bytes()).hexdigest()
                and response["checksums"] == {"pilot.sv": checksum}
                and response["files"] == {"0": "pilot.sv"}
                and all(response[k] == page[k] for k in ("configuration_id", "population_sha256")),
                "response provenance")
    require(page["total"] == 6 and page["offset"] == 0, "page")
    rows = assignments(lines, page["items"])
    paths(lines, rows, replies, 10 if variant.endswith("-1") else 11)
    return dict(variant=variant, source=checksum, assignment_lines=sorted(rows),
                bundle_bytes={p: sum(f.stat().st_size for f in (folder.parent/p).iterdir()) for p in "ABC"},
                reply_bytes=sum(len(json.dumps(r, separators=(",", ":"), sort_keys=True).encode())
                                for r in [page, *replies]))
