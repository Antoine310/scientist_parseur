"""Paired, address-known context costs. No model or remote inference."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys
from time import perf_counter_ns

from rtlprep.census_query import file_sha
from rtlprep.completeness_reference import digest
from rtlprep.native_delivery import build, Delivery
from rtlprep.operator_lookup import encode
from rtlprep.raw_anchors import source_bytes
from scripts.check_local_writers import load

from rtlprep.offline_tokens import RANK_SHA, PACKAGE_SHA, tokenizer


def pair(reply, lines):
    row, = reply["items"]
    assert row["status"] == "physical"
    start, end = row["span"]
    assert start[0] == end[0] and 1 <= start[1] <= end[1] <= len(lines)
    text = b"\n".join(lines[start[1]-1:end[1]]).decode()
    content = {k: row[k] for k in ("lhs", "operator", "rhs")}
    raw = {k: v for k, v in row.items() if k not in content}
    raw["lines"] = text
    return dict(raw=encode(dict(reply, items=[raw])), structured=encode(reply),
                raw_body=text.encode(), structured_body=encode(content))


def measure(root, reports, stem, enc):
    name = stem+".json"
    path = reports / "rq-native-delivery" / name
    sha = file_sha(path)
    data = {k: load(reports / ("rq-native-"+k) / name)
            for k in ("census", "identifiers", "members", "writes", "bodies")}
    t = perf_counter_ns()
    raw = encode(build(root, **data))
    times = dict(build_ns=perf_counter_ns()-t)
    assert sha256(raw).hexdigest() == sha
    t = perf_counter_ns()
    view = Delivery(path, sha)
    times["load_ns"] = perf_counter_ns()-t
    files, samples, durations = {}, [], []
    totals, comparison, excluded = Counter(), Counter(), Counter()
    for row in view.by_family["assignment"]:
        if row["status"] != "physical":
            excluded[row["status"]] += 1
            continue
        i = row["span"][0][0]
        if i not in files:
            filename = view.data["files"][i]
            files[i] = source_bytes(root, filename, view.data["checksums"][filename]).split(b"\n")
        t = perf_counter_ns()
        reply = view.query("assignment", row["instance"], row["slot"])
        durations.append(perf_counter_ns()-t)
        costs = {}
        for key, payload in pair(reply, files[i]).items():
            costs[key] = len(enc.encode_ordinary(payload.decode()))
            totals[key+"_bytes"] += len(payload)
            totals[key+"_tokens"] += costs[key]
        diff = costs["structured"]-costs["raw"]
        comparison["more" if diff > 0 else "less" if diff < 0 else "equal"] += 1
        samples.append([row["instance"], row["slot"], costs])
    durations.sort()
    times.update(query_median_ns=durations[len(durations)//2], query_total_ns=sum(durations))
    return dict(snapshot_sha256=sha, snapshot_bytes=len(raw), tokenizer="tiktoken-0.12.0/cl100k_base",
                ranks_sha256=RANK_SHA, totals=dict(totals), comparison=dict(comparison),
                count=len(samples), excluded=dict(excluded), pairs_sha256=digest(samples)), times


def check(cv32, cv64, reports, archive, out):
    out.mkdir(parents=True)
    enc = tokenizer(archive)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        result, times = measure(root, reports, stem, enc)
        assert result["count"] == (3800 if stem == "cv32e40p" else 19644)
        print(stem, result["totals"], result["comparison"], times)
        (out / (stem+".json")).write_bytes(encode(result))
        (out / (stem+"-timing.json")).write_bytes(encode(times))


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
