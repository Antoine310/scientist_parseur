"""Compare cross-file line retrieval with two lexical candidate sets."""
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import sys
from time import perf_counter_ns

from rtlprep.census_query import file_sha
from rtlprep.completeness_reference import digest
from rtlprep.native_delivery import Delivery
from rtlprep.operator_lookup import encode
from rtlprep.raw_anchors import lex, source_bytes
from scripts.check_rq_native_cost import tokenizer, RANK_SHA


def index_sources(root, data):
    lines, diagnostics = [], {}
    all_names, filtered = defaultdict(list), defaultdict(list)
    for i, name in enumerate(data["files"]):
        raw = source_bytes(root, name, data["checksums"][name])
        lines.append(raw.decode().split("\n"))
        tokens, count = lex(raw)
        if count:
            diagnostics[name] = count
        previous = None
        for (line, col), (_, kind, text) in tokens.items():
            if kind == "Identifier":
                point = (i, line, col)
                all_names[text].append(point)
                if previous != ".":
                    filtered[text].append(point)
            previous = text
    return lines, (all_names, filtered), diagnostics


def classify(points, target):
    if target not in points:
        return "miss"
    return "unique" if len(points) == 1 else "ambiguous"


def measure(root, path, enc):
    sha = file_sha(path)
    start = perf_counter_ns()
    view = Delivery(path, sha)
    middle = perf_counter_ns()
    lines, indices, diagnostics = index_sources(root, view.data)
    times = dict(snapshot_load_ns=middle-start, lexical_index_ns=perf_counter_ns()-middle)

    @lru_cache(maxsize=8192)
    def cost(locations):
        payload = [[i, line, lines[i][line-1]] for i, line in locations]
        return len(enc.encode_ordinary(encode(payload).decode()))

    @lru_cache(maxsize=4096)
    def candidates(name, source):
        return tuple(tuple(p for p in index.get(name, ()) if p[0] != source) for index in indices)

    counts, totals, samples, queries = Counter(), Counter(), [], set()
    for site in view.by_family["member_access"]:
        source = site["use"][0]
        if site["status"] == "macro_field":
            counts["macro"] += 1
            continue
        assert site["status"] == "field"
        if site["declaration"][0] == source:
            counts["local"] += 1
            continue
        counts["external"] += 1
        key = site["name"], source
        queries.add(key)
        groups = candidates(*key)
        row, = view.query("member_access", site["instance"], site["slot"])["items"]
        target = tuple(row["declaration"])
        outcomes = [classify(group, target) for group in groups]
        for label, outcome in zip(("all", "filtered"), outcomes):
            counts[label+"_"+outcome] += 1
        costs = {}
        if "miss" not in outcomes:
            counts["paired"] += 1
            for label, points in zip(("all", "filtered", "resolved"), (*groups, (target,))):
                locations = tuple(sorted({p[:2] for p in points}))
                costs[label+"_lines"] = len(locations)
                costs[label+"_tokens"] = cost(locations)
            totals.update(costs)
        samples.append([site["instance"], site["slot"], outcomes, costs])
    return dict(snapshot_sha256=sha, tokenizer="tiktoken-0.12.0/cl100k_base", ranks_sha256=RANK_SHA,
                lexical_queries=len(queries), diagnostics=diagnostics, counts=dict(counts),
                samples_sha256=digest(samples), totals=dict(totals)), times


def check(cv32, cv64, delivery, archive, out):
    out.mkdir(parents=True)
    enc = tokenizer(archive)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        result, times = measure(root, delivery/name, enc)
        print(stem, result, times)
        expected = (37, 5, 0) if stem == "cv32e40p" else (8813, 1328, 123)
        counts = result["counts"]
        assert tuple(counts.get(k, 0) for k in ("external", "local", "macro")) == expected
        assert counts["paired"] == expected[0] and not result["diagnostics"]
        (out/name).write_bytes(encode(result))
        (out/(stem+"-timing.json")).write_bytes(encode(times))


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
