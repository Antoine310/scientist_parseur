"""Aggregate-only preflight on an already authenticated, operator-owned private copy."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import subprocess
import tempfile
from time import perf_counter_ns

from rtlprep.dependencies import build_dependency_graph
from rtlprep.index import build_index
from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from scripts.lot6_build import protocol
from scripts.lot7_isolate import deliver, grade, isolated, reference
from scripts.lot7_reserve import digest, parse_json, read_file, verified

GRAPH = ("schema_version", "backend", "counts", "warnings", "limitations", "edges")


def prepare(design: dict, scratch: Path):
    """No stimulus, question, solution or scope hint is passed to the analyzers."""
    require(design.keys() in ({"system.sv"}, {"system.sv", "bridge.sv", "receiver.sv"}), "scope")
    with tempfile.TemporaryDirectory(dir=scratch) as empty:
        root = Path(empty)
        for file, text in design.items():
            (root/file).write_text(text)
        result = subprocess.run(["slang", "--top", "system_top", "--disable-instance-caching",
                                 "--ast-json", "ast.json", "--ast-json-source-info", *sorted(design)],
                                cwd=root, timeout=30, capture_output=True)
        require(result.returncode == 0, "private elaboration")
        tree = parse_json((root/"ast.json").read_bytes())
        index = build_index(tree, expected_top="system_top")
        graph = build_dependency_graph(tree, expected_top="system_top", index=index)
        projection = {k: graph[k] for k in GRAPH}
        require(str(root.resolve()).encode() not in encode([index, projection]), "nonportable source")
        return index, projection


def control(case, table, j):
    answer = reference(case, table, j)
    require(grade(case, table, j, encode(answer))["status"] == "review", "reference")
    changed = dict(answer, support=answer["support"][1:])
    wrong = dict(answer, trace=[0]*8, witnesses=[])
    if j < 2:
        wrong["trace"] = [answer["trace"][0] ^ 1, *answer["trace"][1:]]
    require(grade(case, table, j, None)["status"] == "missing"
            and grade(case, table, j, b"{}")["status"] == "invalid"
            and grade(case, table, j, encode(changed))["status"] == "mismatch"
            and grade(case, table, j, encode(wrong))["status"] == "mismatch", "negative control")


def exercise(root: Path, ranks: Path, scratch: Path):
    verified(root)
    enc = tokenizer(ranks)
    caps = protocol()["static_inputs"]
    cases = parse_json(read_file(root/"cases.json"))
    tables = parse_json(read_file(root/"expected.json"))
    version = subprocess.check_output(["slang", "--version"], timeout=10)
    require(version.strip() == b"slang version 12.1.0+42710c788", "slang version")
    counters, total, digests = defaultdict(Counter), Counter(), set()
    construction = 0
    for i, case in enumerate(cases):
        cell = counters[case["task"] + "/" + case["stratum"]]
        base = case["designs"][0]
        start = perf_counter_ns()
        index, graph = prepare(base, scratch)
        construction += perf_counter_ns() - start
        locations = {f"{loc['file']}:{loc['line']}" for edge in graph["edges"]
                     if (loc := edge["location"]) and loc.get("line")}
        cell.update(bases=1, edges=len(graph["edges"]), warnings=len(graph["warnings"]))
        for j, task in enumerate(case["questions"]):
            raw = deliver(base, task, case["task"] == "modification")
            for arm, msg in (("raw", raw), ("index", dict(raw, index=index)),
                             ("edges", dict(raw, index=index, graph=graph))):
                buf = encode(msg)
                require(len(buf) <= 2**20 and digest(buf) not in digests, "duplicate or oversized")
                digests.add(digest(buf))
                isolated(buf, scratch)
                tokens = len(enc.encode_ordinary(buf.decode()))
                cell[arm] += tokens
                for cap in caps:
                    cell[f"{arm}_{cap}"] += tokens <= cap
            rubric = case["rubrics"][j]
            wanted = set(rubric["anchors"])
            cell.update(anchors=len(wanted), pointed=len(wanted & locations), questions=1)
            control(case, tables[str(i)], j)
    for cell in counters.values():
        require(cell["bases"] == 4 and cell["questions"] == 12, "incomplete cell")
        total.update(cell)
    require(len(counters) == 6 and len(digests) == 216, "message population")
    return dict(cells=counters, total=total, setup_ns=construction, messages=len(digests),
                manifest=digest(read_file(root/"nonce") + encode(sorted(digests))),
                api_calls=0, output_tokens=None, strict_success=None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("ranks", type=Path)
    parser.add_argument("scratch", type=Path)
    args = parser.parse_args()
    try:
        stats = exercise(args.root, args.ranks, args.scratch)
    except (OSError, ValueError, KeyError, TypeError, RecursionError, AttributeError, subprocess.SubprocessError):
        parser.exit(1, "Preflight rejected. Inspect on the private host.\n")
    print(encode(stats).decode())
