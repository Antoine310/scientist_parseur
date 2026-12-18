"""Audit R1b against physical lines, manual targets and frozen full messages."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.raw_anchors import source_bytes
from scripts.paired_cpu import CASES
from scripts.paired_ports import QUESTIONS, request
from scripts.parent_panel import sources
from scripts.port_answers import CPU, PANEL

MODES = ("R0", "R1", "R1b", "R2", "R3", "R4")


def check_lines(row, files, answers):
    spans = row["blocks"]
    counts = {p.split(".")[-1]: 0 for p, _ in row["targets"]}
    delivered = {}
    for file, hits in spans.items():
        raw = files[file].splitlines()
        kept = set()
        for h in hits:
            require(1 <= h["first"] <= h["last"] <= len(raw), "span")
            counts[h["name"]] += 1
            kept.update(range(h["first"], h["last"]+1))
        delivered[file] = [str(n)+" "+raw[n-1] for n in sorted(kept)]
    require(counts == row["candidates"] and delivered == row["excerpt"], "excerpt")
    matches = []
    for (path, _), (_, file, line) in zip(row["targets"], answers, strict=True):
        hits = spans.get(file, [])
        matches.append(any(h["name"] == path.split(".")[-1] and h["first"] <= line <= h["last"]
                           for h in hits))
    return matches


def reconcile(row, original, files, targets, answers, enc):
    require(row["targets"] == original["targets"] == targets, "question drift")
    matches = check_lines(row, files, answers)
    context = json.dumps(row["excerpt"], sort_keys=True, separators=(",", ":")).encode()
    msg = request(targets, "R1", context)
    count = len(enc.encode_ordinary(msg.decode()))
    require(row["message"] == dict(tokens=count, bytes=len(msg),
                                   sha256=sha256(msg).hexdigest()), "message drift")
    prices = {k: v["message"]["tokens"] for k, v in original["arms"].items()}
    require(set(prices) == set(MODES)-{"R1b"}, "historical modes")
    prices["R1b"] = count
    return dict(lines_present=matches, tokens=prices, ambiguous=any(
        v > 1 for v in row["candidates"].values()))


def summary(rows):
    out = {}
    for b in (2048, 8192):
        fits = {m: sorted(k for k, v in rows.items() if v["tokens"][m] <= b) for m in MODES}
        common = set.intersection(*(set(fits[m]) for m in ("R1b", "R2", "R3", "R4")))
        out[str(b)] = dict(fits=fits, all_six=sorted(common & set(fits["R0"]) & set(fits["R1"])),
                           blocks_and_views=sorted(common))
    return dict(rows=rows, budgets=out)


def run(reports, roots, enc):
    def read(name):
        return json.loads((reports/"rq-o8-views"/(name+".json")).read_bytes())

    result = {}
    for group, original, blocks, designs in [
        ("panel", read("paired"), read("blocks"), ["0", "1"]),
        ("cpu", read("cpu"), read("cpu-blocks"), sorted(roots)),
    ]:
        rows = {}
        for design in designs:
            if group == "panel":
                files = {f: raw.decode() for f, raw in sources(int(design)).items()}
                cases, answers = QUESTIONS, PANEL
            else:
                manifest = json.loads((reports/"rq-nba-decisions"/(design+".json")).read_bytes())
                files = {f: source_bytes(roots[design], f, h).decode()
                         for f, h in manifest["checksums"].items()}
                cases, answers = CASES[design], CPU[design]
            for key, targets in cases.items():
                name = design+"/"+key
                rows[name] = reconcile(blocks[name], original[name], files, targets, answers[key], enc)
        require(rows.keys() == original.keys() == blocks.keys(), "population drift")
        result[group] = summary(rows)
    return result


if __name__ == "__main__":
    reports, core, rv, ranks = map(Path, sys.argv[1:])
    print(json.dumps(run(reports, {"cv32e40p": core, "cva6-rv64": rv}, tokenizer(ranks)),
                     sort_keys=True))
