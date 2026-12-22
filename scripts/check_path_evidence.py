"""Frozen two-core questions, #445 accounting and separate local latency samples."""
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median
import sys
from time import perf_counter_ns

from rtlprep.census_query import file_sha
from rtlprep.compact_paths import expand
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from rtlprep.path_budget import PathBudget, rollout
from rtlprep.path_evidence import inspect_pages
from rtlprep.port_paths import PortPaths
from rtlprep.raw_anchors import lex, source_bytes
from rtlprep.signal_context import SignalContext
from scripts.check_path_budget import CAPS, cost
from scripts.evidence_cases import CASES, PORTS, WRITES


def verify_oracle(root, data, sequences):
    sources = {}
    for key in {k for seq in sequences for k in seq}:
        file = (PORTS.get(key) or WRITES[key])[0]
        if file not in sources:
            raw = source_bytes(root, file, data["checksums"][file])
            sources[file] = raw.decode().splitlines()
        lines = sources[file]
        if key in PORTS:
            _, n, port, signal = PORTS[key]
            line = "".join(lines[n-1].split())
            assert "."+port+"("+signal+")" in line or (port == signal and line == "."+port+","), key
        else:
            _, first, last, lhs, op, guard = WRITES[key]
            text = "".join("".join(lines[first-1:last]).split())
            assert lhs+op in text and ";" in lines[last-1]
            if guard:
                assert re.search(r"\bif\s*\(", lines[guard[0]-1])
    return sources


def collect(graph, enc, seed, cap):
    if cap:
        return list(rollout(PathBudget(graph, enc), dict(seed, tokens=cap)))
    pages = []
    offset = 0
    while offset is not None:
        page = graph.query(**seed, offset=offset, limit=7, conditions=True, presentation="auto")
        pages.append(dict(page=page))
        offset = page["next_offset"]
    return pages


def check_cost(enc, seed, cap, replies, expected):
    calls = []
    offset = 0
    request = dict(request=dict(seed, tokens=cap))
    for reply in replies:
        if not cap:
            request = dict(seed, offset=offset, limit=7, conditions=True, presentation="auto")
        calls.append([cost(enc, request), cost(enc, reply if cap else reply["page"])])
        if "page" in reply:
            offset = reply["page"]["next_offset"]
        if "resume" in reply:
            request = dict(request=dict(resume=reply["resume"]))
    assert calls == [row[:2] for row in expected]
    return sum(map(sum, calls))


def check_tokens(pages, sources, required):
    # Independent physical token stream check for each delivered assignment of interest.
    for payload in pages:
        page = expand(payload) if "format" in payload else payload
        for rows in page["facts"].values():
            for w in rows.values():
                a, b = w["span"]
                file = page["files"][str(a[0])]
                if not any(k in WRITES and WRITES[k][:2] == (file, a[1]) for k in required):
                    continue
                text = "\n".join(sources[file][a[1]-1:b[1]])
                tokens, diag = lex((text+"\n").encode())
                assert not diag
                expected = [v[2] for loc, v in tokens.items()
                            if (1, a[2]) <= loc <= (b[1]-a[1]+1, b[2])]
                assert expected == w["lhs"]+[w["operator"]]+w["rhs"]


def terminal_probe(graph, enc, pages, sequences, sources):
    page, = [expand(p) if "format" in p else p for p in pages]
    row, = [r for r in page["ports"] if r["instance"] == "cva6.i_frontend"]
    query = dict(name=row["port"], instance=row["instance"], kind="port", detail=True)
    response = graph.view.query(**query)
    evidence = inspect_pages(pages, PORTS, WRITES, sequences, sources,
                             graph.view.data["checksums"], response)
    check_tokens([response], sources, evidence["required"])
    assert evidence["complete"]
    return dict(query=query, tokens=cost(enc, query)+cost(enc, response),
                response_sha256=sha256(encode(response)).hexdigest(), evidence=evidence)


def evaluate(graph, enc, root, stem, history):
    data = graph.view.data
    assert history["snapshot_sha256"] == graph.view.header["snapshot_sha256"]
    assert history["caps"] == list(CAPS)
    ledger = {(r[0], r[1]): r for r in history["samples"]}
    results, timings = [], {}
    for code, suffix, question, patterns in CASES[stem]:
        sequences = [x.split() for x in patterns]
        sources = verify_oracle(root, data, sequences)
        instance = ("cv32e40p_core." if stem == "cv32e40p" else "cva6.")+suffix
        name = PORTS[sequences[0][0]][2]
        seed = dict(name=name, kind="port", instance=instance, direction="downstream", depth=4)
        address, = [k for k, row in graph.rows.items() if k[0] == instance and row["port"] == name]
        ref = ledger[address]
        modes = (0, *CAPS)
        profiles = {}
        for k, cap in enumerate(modes):
            replies = collect(graph, enc, seed, cap)
            tokens = check_cost(enc, seed, cap, replies, ref[3+k])
            pages = [r["page"] for r in replies if "page" in r]
            evidence = inspect_pages(pages, PORTS, WRITES, sequences, sources, data["checksums"])
            check_tokens(pages, sources, evidence["required"])
            profiles[str(cap)] = dict(evidence, tokens=tokens, calls=len(replies),
                                      stop=replies[-1].get("stop", "end"),
                                      transcript_sha256=sha256(encode(replies)).hexdigest())
            if code == "V6":
                probe = terminal_probe(graph, enc, pages, sequences, sources)
                probe["cumulative"] = tokens+probe["tokens"]
                profiles[str(cap)]["exploratory"] = probe
        timings[code] = {str(cap): [] for cap in modes}
        for j in range(5):
            for cap in modes[j%3:]+modes[:j%3]:
                start = perf_counter_ns()
                replies = collect(graph, enc, seed, cap)
                elapsed = perf_counter_ns()-start
                assert sha256(encode(replies)).hexdigest() == profiles[str(cap)]["transcript_sha256"]
                timings[code][str(cap)].append(elapsed)
        for cap in CAPS:
            assert set(profiles["0"]["missing"]) <= set(profiles[str(cap)]["missing"])
            assert set(profiles["0"]["unbound"]) <= set(profiles[str(cap)]["unbound"])
        results.append(dict(id=code, question=question, sequences=sequences, query=seed, profiles=profiles))
        print(code, [(v["stop"], v["missing"], v["unbound"]) for v in profiles.values()])
    return results, timings


def run(cv32, cv64, snapshots, history, ranks, out):
    out.mkdir(parents=True)
    enc = tokenizer(ranks)
    for root, stem in zip((cv32, cv64), CASES, strict=True):
        path = snapshots/(stem+".json")
        graph = PortPaths(SignalContext(path, file_sha(path)))
        prior = json.loads((history/path.name).read_bytes())
        results, timings = evaluate(graph, enc, root, stem, prior)
        missing = {"F6": ["latch_ex", "pc_ex"], "V3": ["flags", "single"],
                   "V4": ["commit_csr"], "V5": ["commit_fe"]}
        for case in results:
            for mode, profile in case["profiles"].items():
                expected = missing.get(case["id"], []) if mode == "2048" else []
                if case["id"] == "V6":
                    expected = ["redirect"]
                assert profile["missing"] == expected and profile["complete"] == (not expected)
        report = dict(snapshot_sha256=file_sha(path), history_sha256=file_sha(history/path.name),
                      cases=results, modes=["0", "2048", "8192"])
        (out/path.name).write_bytes(encode(report))
        (out/(stem+"-timing.json")).write_bytes(encode(timings))
        print(stem, [median(median(x[str(cap)]) for x in timings.values()) for cap in (0, *CAPS)])


if __name__ == "__main__":
    run(*(Path(x) for x in sys.argv[1:]))
