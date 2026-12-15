"""Measure physical context at fixed two-edge depth without inference."""
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_context import lexical, locations, paths, predicates
from rtlprep.operator_lookup import encode
from rtlprep.raw_anchors import source_bytes
from scripts.check_local_writers import load
from scripts.check_rq_native_cost import tokenizer, RANK_SHA


def measure(root, delivery, branches, chains, scopes, enc):
    ids = {k: delivery[k] for k in ("configuration_id", "population_sha256")}
    assert all(r[k] == v for r in (branches, chains, scopes) for k, v in ids.items())
    by_path = defaultdict(dict)
    for row in delivery["items"]:
        if row["status"] == "physical":
            by_path[row["instance"]][row["slot"]] = row

    @lru_cache(maxsize=256)
    def lines(i):
        name = delivery["files"][i]
        return source_bytes(root, name, delivery["checksums"][name]).decode().split("\n")

    @lru_cache(maxsize=1024)
    def tokens(points):
        return len(enc.encode_ordinary(encode([[i, n, lines(i)[n-1]] for i, n in points]).decode()))

    totals, samples = Counter(), []
    for path, block in sorted(chains["items"].items()):
        rows = {s: by_path[path][s] for s, _ in block["reads"]}
        guards = predicates(block, scopes["items"].get(path, []), branches["items"].get(path, []))
        resolved = paths(block["edges"])
        assert sum(map(len, resolved.values())) == block["paths"]
        candidates = paths(lexical(rows))
        for end, group in sorted(resolved.items()):
            other = candidates.get(end, set())
            stats = Counter(queries=1, paths=len(group), candidates=len(other), missing=len(group-other))
            if group <= other:
                stats["paired"] = 1
                for label, triples in (("lexical", other), ("resolved", group)):
                    slots = sorted({s for triple in triples for s in triple})
                    spans = [rows[s]["span"] for s in slots]
                    extra = [pred for s in slots for pred in guards.get(s, ())]
                    stats[label+"_body"] = tokens(locations(spans))
                    stats[label+"_tokens"] = tokens(locations(spans+extra))
                    stats[label+"_guarded"] = int(bool(extra))
                delta = stats["resolved_tokens"]-stats["lexical_tokens"]
                stats["less" if delta < 0 else "more" if delta > 0 else "equal"] = 1
            totals.update(stats)
            samples.append([path, end, dict(stats)])
    return dict(**ids, tokenizer="tiktoken-0.12.0/cl100k_base", ranks_sha256=RANK_SHA,
                totals=dict(totals), samples=samples, samples_sha256=digest(samples))


def check(cv32, cv64, delivery, branches, chains, scopes, archive, out):
    out.mkdir(parents=True)
    enc = tokenizer(archive)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        data = measure(root, *(load(p/name) for p in (delivery, branches, chains, scopes)), enc)
        print(stem, data["totals"])
        assert data["totals"]["paths"] == (2115 if stem == "cv32e40p" else 26402)
        (out/name).write_bytes(encode(data))


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
