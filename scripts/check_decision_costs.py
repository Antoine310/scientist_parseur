"""Offline cumulative cost. Selection sees delivered endpoints, never expected facts."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.census_query import file_sha
from rtlprep.compact_paths import expand
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from rtlprep.path_evidence import inspect_pages
from rtlprep.port_paths import PortPaths
from rtlprep.signal_context import SignalContext
from scripts.check_decision_pages import check
from scripts.check_path_budget import cost
from scripts.check_path_evidence import collect, check_tokens, verify_oracle
from scripts.evidence_cases import CASES, PORTS, WRITES


def endpoints(pages):
    names = set()
    for payload in pages:
        page = expand(payload) if "format" in payload else payload
        ports = {(r["instance"], r["slot"]): r["port"] for r in page["ports"]}
        for path in page["paths"]:
            address = tuple(path["ports"][-1])
            names.add((address[0], ports[address]))
    return [dict(instance=i, name=p, kind="port", detail=True) for i, p in sorted(names)]


def charge(enc, pairs):
    counts = [(cost(enc, q), cost(enc, r)) for q, r in pairs]
    sent = sum(x for x, _ in counts)
    received = sum(y for _, y in counts)
    return dict(calls=len(counts), request=sent, response=received, total=sent+received)


def baseline(seed, cap, replies):
    request = dict(request=dict(seed, tokens=cap))
    offset = 0
    for reply in replies:
        if not cap:
            request = dict(seed, offset=offset, limit=7, conditions=True, presentation="auto")
        yield request, reply if cap else reply["page"]
        if "page" in reply:
            offset = reply["page"]["next_offset"]
        if "resume" in reply:
            request = dict(request=dict(resume=reply["resume"]))


def evaluate(graph, enc, case, cap, sources):
    ref = case["profiles"][str(cap)]
    seed = case["query"]
    replies = collect(graph, enc, seed, cap)
    assert sha256(encode(replies)).hexdigest() == ref["transcript_sha256"]
    pairs = list(baseline(seed, cap, replies))
    before = charge(enc, pairs)
    assert before["total"] == ref["tokens"]
    pages = [r["page"] for r in replies if "page" in r]
    attempts = [(q, graph.view.query(**q)) for q in endpoints(pages)]
    evidence = (pages, PORTS, WRITES, case["sequences"], sources, graph.view.data["checksums"])
    prior = inspect_pages(*evidence)
    assert all(v == ref[k] for k, v in prior.items())
    missing, unbound = set(prior["missing"]), set(prior["unbound"])
    probes = []
    for query, answer in attempts:
        entry = dict(query=query, status=answer["status"], digest=sha256(encode(answer)).hexdigest(),
                     tokens=charge(enc, [(query, answer)]))
        probes.append(entry)
        if answer["status"] != "matched" or answer["known"] != 1 or answer["returned"] != 1:
            continue
        result = inspect_pages(*evidence, answer)
        check_tokens([answer], sources, result["required"])
        entry["evidence"] = result
        missing.intersection_update(result["missing"])
        unbound.intersection_update(result["unbound"])
    if case["id"] == "V6":
        oracle = ref["exploratory"]
        selected, = [p for p in probes if p["query"] == oracle["query"]]
        assert selected["digest"] == oracle["response_sha256"]
        assert selected["tokens"]["total"] == oracle["tokens"] == 680
        assert selected["evidence"]["complete"]
    total = charge(enc, pairs+attempts)
    return dict(before=before, prior=prior, probes=probes, after=total,
                exceeds_initial=(total["total"] > cap if cap else None),
                missing=sorted(missing), unbound=sorted(unbound), complete=not missing and not unbound)


def run(folder, cv32, cv64, snapshots, history, ranks):
    enc = tokenizer(ranks)
    local = {}
    for key, cases in check(folder).items():
        local[key] = {}
        for target, turns in cases.items():
            local[key][target] = {stage: charge(enc, [(q, r) for q, r in turns if q["stage"] in stages])
                                  for stage, stages in [("summary", ["summary"]),
                                                        ("detail", ["summary", "detail"]),
                                                        ("rtl", ["summary", "detail", "rtl"])]}
    modes = {k: {} for k in ("0", "2048", "8192")}
    for root, stem in zip((cv32, cv64), CASES, strict=True):
        path = snapshots/(stem+".json")
        graph = PortPaths(SignalContext(path, file_sha(path)))
        prior = json.loads((history/path.name).read_bytes())
        assert prior["snapshot_sha256"] == file_sha(path)
        for case, (code, _, _, patterns) in zip(prior["cases"], CASES[stem], strict=True):
            assert case["id"] == code and case["sequences"] == [x.split() for x in patterns]
            sources = verify_oracle(root, graph.view.data, case["sequences"])
            for cap in modes:
                modes[cap][code] = evaluate(graph, enc, case, int(cap), sources)
    for cap, rows in modes.items():
        assert len(rows) == 12
        assert sum(r["prior"]["complete"] for r in rows.values()) == (7 if cap == "2048" else 11)
        assert sum(len(r["prior"]["required"]) for r in rows.values()) == 46
    return dict(local=local, intermodule=modes)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps(run(*(Path(x) for x in sys.argv[1:])), sort_keys=True))
