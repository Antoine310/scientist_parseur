"""Reconstruct the frozen dry-run messages and count them without the producer's counters."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from time import perf_counter_ns

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from scripts.lot7_dry import prepare
from scripts.lot7_isolate import FORMAT
from scripts.lot7_reserve import parse_json, read_file, verified

# Nonce + sorted message digests, frozen before separating graph and token counts.
MANIFEST = "48f21113db91801a574c9645d8b7a88090566abe8e59db88c227634883ebe974"
ARMS = ("raw", "index", "edges")
CAPS = (8192, 32768, 65536)


def canonical(record) -> bytes:
    return json.dumps(record, ensure_ascii=True, separators=(",", ":"), sort_keys=True).encode()


def rebuild(sources, task, cpu, index, graph):
    rule = ("Mémoire de programme de seize octets, d=words[pc] avant chaque front utile. "
            if cpu else "Au front utile i (0 à 7), d=words[i]. ")
    message = {"format": rule + FORMAT, "words": task["words"], "question": task["question"],
               "rtl": {k: list(enumerate(v.splitlines(), 1)) for k, v in sources.items()}}
    return (canonical(message), canonical({**message, "index": index}),
            canonical({**message, "index": index, "graph": graph}))


def measure(blobs, tokenizer):
    sizes = []
    for buf in blobs:
        tokens = tokenizer.encode(buf.decode("ascii"), disallowed_special=())
        require(tokenizer.decode_bytes(tokens) == buf, "token round trip")
        sizes.append(len(tokens))
    return sizes


def check_cell(cell: dict, rows: list, edges: int, warnings: int, hits: list):
    require(len(rows) == 12 and len(hits) == 12, "cell size")
    expected = dict(bases=4, questions=12, graph_edges=edges, warnings=warnings,
                    pointed=sum(h[0] for h in hits), anchors=sum(h[1] for h in hits))
    for arm, sizes in zip(ARMS, zip(*rows, strict=True), strict=True):
        expected[arm] = sum(sizes)
        for limit in CAPS:
            expected[f"{arm}_{limit}"] = sum(size <= limit for size in sizes)
    require(canonical(cell) == canonical(expected), "counter drift")


def audit(root: Path, ranks: Path, scratch: Path, report: dict):
    data = verified(root)
    cases = parse_json(data["cases.json"])
    enc = tokenizer(ranks)
    digests, groups = [], {}
    for case in cases:
        key = case["task"] + "/" + case["stratum"]
        groups.setdefault(key, []).append(case)
    require(set(report["cells"]) == set(groups) and len(groups) == 6, "cells")
    render_ns, read_ns = 0, 0
    for key, block in groups.items():
        edges, warnings, hits, rows = 0, 0, [], []
        for case in block:
            base = case["designs"][0]
            idx, graph = prepare(base, scratch)
            edges += len(graph["edges"])
            warnings += len(graph["warnings"])
            sites = [row["location"] for row in graph["edges"]]
            for task, rubric in zip(case["questions"], case["rubrics"], strict=True):
                start = perf_counter_ns()
                blobs = rebuild(base, task, case["task"] == "modification", idx, graph)
                render_ns += perf_counter_ns() - start
                start = perf_counter_ns()
                decoded = [parse_json(buf) for buf in blobs]
                read_ns += perf_counter_ns() - start
                require([canonical(m) for m in decoded] == list(blobs), "JSON round trip")
                digests.extend(sha256(b).hexdigest() for b in blobs)
                rows.append(measure(blobs, enc))
                matched = 0
                for ref in rubric["anchors"]:
                    file, line = ref.split(":")
                    matched += any(p and p["file"] == file and p["line"] == int(line) for p in sites)
                hits.append((matched, len(rubric["anchors"])))
        check_cell(report["cells"][key], rows, edges, warnings, hits)
    manifest = sha256(data["nonce"] + canonical(sorted(digests))).hexdigest()
    require(report["manifest"] == MANIFEST == manifest and
            report["messages"] == len(set(digests)) == len(digests) == 216, "message drift")
    cells = list(report["cells"].values())
    combined = {k: sum(c[k] for c in cells) for k in cells[0]}
    require(canonical(report["total"]) == canonical(combined)
            and type(report["api_calls"]) is int and report["api_calls"] == 0
            and report["output_tokens"] is report["strict_success"] is None, "aggregate")
    return dict(render_ns=render_ns, read_ns=read_ns, messages=len(digests),
                two_pass_input_tokens=2*sum(combined[arm] for arm in ARMS))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "ranks", "scratch", "report"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        stats = audit(args.root, args.ranks, args.scratch, parse_json(read_file(args.report)))
    except (OSError, ValueError, KeyError, TypeError, RecursionError, AttributeError, subprocess.SubprocessError):
        parser.exit(1, "Message audit rejected. Inspect on the private host.\n")
    print(canonical(stats).decode())
