"""Linux process-cold costs on pinned Q6 inputs. No performance pass threshold."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import perf_counter_ns

from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from rtlprep.port_paths import PortPaths
from rtlprep.signal_context import SignalContext
from scripts.evidence_cases import CASES
from scripts.check_path_evidence import collect


def rss():
    import resource
    require(sys.platform == "linux", "RSS units require Linux")
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss


def inventory(graph):
    forward = Counter((a, b, site) for a, links in graph.forward.items() for b, site in links)
    reverse = Counter((a, b, site) for b, links in graph.backward.items() for a, site in links)
    require(forward == reverse, "asymmetric links")
    require(all(a in graph.rows and b in graph.rows for a, b, _ in forward), "foreign port")
    return dict(ports=len(graph.rows), links=forward.total(),
                links_sha256=sha256(encode(sorted(forward.elements(), key=encode))).hexdigest())


def replay(graph, cases, turn):
    ordered = cases[turn:]+cases[:turn]
    samples = []
    for repeat in range(2):
        for case in ordered:
            start = perf_counter_ns()
            raw = encode(collect(graph, None, case["query"], 0))
            elapsed = perf_counter_ns()-start
            digest = sha256(raw).hexdigest()
            require(digest == case["profiles"]["0"]["transcript_sha256"], "Q6 drift")
            samples.append(dict(code=case["id"], repeat=repeat, elapsed_ns=elapsed,
                                sha256=digest, size=len(raw)))
    return samples


def latencies(samples):
    orders = [[x["code"] for x in s["queries"]] for s in samples]
    codes = orders[0][:6]
    require(len(set(codes)) == 6, "question identities")
    for turn, order in enumerate(orders):
        require(order == (codes[turn:]+codes[:turn])*2, "query order")
        require([q["repeat"] for q in samples[turn]["queries"]] == [0]*6+[1]*6, "repeat")
    first = [s["queries"][0]["elapsed_ns"] for s in samples]
    warm = [s["queries"][6]["elapsed_ns"] for s in samples]
    return dict(first_ns=median(first), second_ns=median(warm),
                queried_kib=median(s["queried_kib"] for s in samples))


def worker(path, history, turn):
    ref = json.loads(history.read_bytes())
    before = rss()
    start = perf_counter_ns()
    view = SignalContext(path, ref["snapshot_sha256"])
    loaded = perf_counter_ns()
    graph = PortPaths(view)
    ready = perf_counter_ns()
    sample = dict(turn=turn, load_ns=loaded-start, graph_ns=ready-loaded,
                  build_ns=ready-start, before_kib=before, built_kib=rss())
    require([c["id"] for c in ref["cases"]] == [r[0] for r in CASES[path.stem]], "Q6 panel")
    sample["queries"] = replay(graph, ref["cases"], turn)
    sample["queried_kib"] = rss()
    identity = dict(inventory(graph), bytes=path.stat().st_size, **view.header)
    return dict(identity=identity, sample=sample)


def summarize(rows):
    require(len(rows) == 6 and [r["sample"]["turn"] for r in rows] == list(range(6)), "turns")
    identity = rows[0]["identity"]
    require(all(r["identity"] == identity for r in rows), "index drift")
    samples = [r["sample"] for r in rows]
    for s in samples:
        require(s["build_ns"] == s["load_ns"]+s["graph_ns"]
                and min(s["load_ns"], s["graph_ns"]) >= 0, "clock")
        require(s["built_kib"] >= s["before_kib"] > 0, "RSS")
    medians = {k: median(s[k] for s in samples)
               for k in ("load_ns", "graph_ns", "build_ns", "before_kib", "built_kib")}
    return dict(identity=identity, samples=samples, medians=medians)


def amortize(samples):
    """Model the same cyclic prefixes with fresh vs retained indexes."""
    latencies(samples)
    cold = {s["queries"][0]["code"]: s["build_ns"]+s["queries"][0]["elapsed_ns"]
            for s in samples}
    require(len(cold) == len(samples) == 6, "missing first question")
    estimates = {}
    for count in (1, 2, 4, 6):
        trials = []
        for sample in samples:
            prefix = sample["queries"][:count]
            fresh = sum(cold[q["code"]] for q in prefix)
            retained = sample["build_ns"]+sum(q["elapsed_ns"] for q in prefix)
            trials.append(dict(fresh_ns=fresh, retained_ns=retained, saved_ns=fresh-retained))
        estimates[str(count)] = dict(trials=trials, medians={
            k: median(t[k] for t in trials) for k in trials[0]})
    return estimates


def profile(rows):
    result = summarize(rows)
    result["latency"] = latencies(result["samples"])
    result["model"] = amortize(result["samples"])
    return result


def run(snapshots, history):
    data = {stem: [] for stem in CASES}
    for turn in range(6):
        for stem in CASES:
            name = stem+".json"
            cmd = [sys.executable, "-m", "scripts.measure_consultation", "--worker",
                   str(snapshots/name), str(history/name), str(turn)]
            raw = subprocess.check_output(cmd, timeout=30)
            data[stem].append(json.loads(raw))
    return dict(python=platform.python_version(), machine=platform.machine(),
                profiles={k: profile(v) for k, v in data.items()})


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        result = worker(Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4]))
    else:
        result = run(Path(sys.argv[1]), Path(sys.argv[2]))
    print(encode(result).decode())
