"""Reproduce the D4 panel from pinned inputs and audit exact fact repetitions."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.census_query import file_sha
from rtlprep.compact_paths import expand
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from rtlprep.port_paths import PortPaths
from rtlprep.response_pool import pack
from rtlprep.response_reader import rebuild, parse
from rtlprep.response_formats import render
from rtlprep.signal_context import SignalContext
from scripts.check_decision_costs import baseline, charge, endpoints
from scripts.check_path_evidence import collect, check_tokens, verify_oracle
from scripts.evidence_cases import CASES, PORTS, WRITES
from rtlprep.path_evidence import inspect_pages


def digest(obj):
    return sha256(encode(obj)).hexdigest()


def repetition(pages, supplements):
    def census(records):
        return Counter((instance, slot, encode(fact)) for record in records
                       for instance, rows in record["facts"].items() for slot, fact in rows.items())

    left = census(expand(p) if "format" in p else p for p in pages)
    right = census(s for s in supplements if "facts" in s)
    union = left+right
    sites = Counter((i, s) for i, s, _ in union)
    return dict(paths=left.total(), endpoints=right.total(), unique=len(union),
                repeated=union.total()-len(union), shared_distinct=len(left & right),
                variant_sites=sum(v > 1 for v in sites.values()), sites=len(sites))


def panel(enc, snapshots, history, costs):
    prior = json.loads(costs.read_bytes())["intermodule"]
    assert set(prior) == {"0", "2048", "8192"}
    for stem, questions in CASES.items():
        path = snapshots/(stem+".json")
        graph = PortPaths(SignalContext(path, file_sha(path)))
        evidence = json.loads((history/path.name).read_bytes())
        assert evidence["snapshot_sha256"] == file_sha(path)
        for case, (code, *_) in zip(evidence["cases"], questions, strict=True):
            assert code == case["id"]
            for cap in sorted(prior):
                expected = prior[cap][code]
                replies = collect(graph, enc, case["query"], int(cap))
                assert digest(replies) == case["profiles"][cap]["transcript_sha256"]
                pages = [r["page"] for r in replies if "page" in r]
                pairs = list(baseline(case["query"], int(cap), replies))
                assert charge(enc, pairs) == expected["before"]
                supplements = []
                for q, probe in zip(endpoints(pages), expected["probes"], strict=True):
                    answer = graph.view.query(**q)
                    assert q == probe["query"] and digest(answer) == probe["digest"]
                    supplements.append(answer)
                    pairs.append((q, answer))
                assert charge(enc, pairs) == expected["after"]
                yield stem, code, cap, pairs, pages, supplements, expected, graph, case


def audit_restored(restored, expected, graph, case, cap, sources):
    split = expected["before"]["calls"]
    pages = restored[:split]
    if cap != "0":
        pages = [r["page"] for r in pages if "page" in r]
    evidence = (pages, PORTS, WRITES, case["sequences"], sources, graph.view.data["checksums"])
    prior = inspect_pages(*evidence)
    assert prior == expected["prior"]
    check_tokens(pages, sources, prior["required"])
    missing = set(prior["missing"])
    unbound = set(prior["unbound"])
    for answer, probe in zip(restored[split:], expected["probes"], strict=True):
        assert digest(answer) == probe["digest"]
        if "evidence" not in probe:
            assert answer["status"] != "matched" or answer["known"] != 1 or answer["returned"] != 1
            continue
        result = inspect_pages(*evidence, answer)
        assert result == probe["evidence"]
        check_tokens([answer], sources, result["required"])
        missing.intersection_update(result["missing"])
        unbound.intersection_update(result["unbound"])
    assert sorted(missing) == expected["missing"] and sorted(unbound) == expected["unbound"]
    assert (not missing and not unbound) == expected["complete"]
    return dict(required=prior["required"], missing=sorted(missing), unbound=sorted(unbound),
                complete=not missing and not unbound)


def balance(enc, formats, answers, original, evidence, cap):
    request = original["request"]
    grouped = request + len(enc.encode(encode(answers).decode(), disallowed_special=()))
    delta = {name: original["total"]-row["total"] for name, row in formats.items()}
    return dict(evidence, original=original, grouped=grouped, savings=delta,
                exceeds_initial={name: row["total"] > int(cap) if cap != "0" else None
                                 for name, row in formats.items()})


def run(snapshots, history, costs, ranks, out, cv32, cv64):
    enc = tokenizer(ranks)
    out.mkdir(exist_ok=True, parents=True)
    roots = dict(zip(CASES, (cv32, cv64), strict=True))
    reports = {"repetition": {}}
    for stem, code, cap, pairs, pages, supplements, expected, graph, case in panel(
            enc, snapshots, history, costs):
        key = "/".join([stem, code, cap])
        answers = [r for q, r in pairs]
        reports["repetition"][key] = dict(repetition(pages, supplements),
                                          calls=len(pairs), digest=digest(answers))
        packed = pack(answers)
        assert packed["sha256"] == digest(answers)
        reports.setdefault("pool", {})[key] = dict(entries=len(packed["pool"]), digest=digest(packed),
                                                   original=len(encode(answers)), packed=len(encode(packed)))
        restored = rebuild(json.loads(encode(packed)), digest(answers))
        assert encode(restored) == encode(answers)
        reports.setdefault("reconstruction", {})[key] = dict(digest=digest(restored),
                                                            responses=[digest(r) for r in restored])
        sources = verify_oracle(roots[stem], graph.view.data, case["sequences"])
        # All four readers below must match these exact bytes before reporting.
        evidence = audit_restored(restored, expected, graph, case, cap, sources)
        formats = {}
        for mode in ("json", "table", "text", "hybrid"):
            wire = render(packed, mode)
            decoded = parse(wire, mode)
            assert encode(decoded) == encode(packed)
            restored = rebuild(decoded, digest(answers))
            assert encode(restored) == encode(answers)
            tokens = len(enc.encode(wire.decode(), disallowed_special=()))
            formats[mode] = dict(bytes=len(wire), response=tokens, sha256=sha256(wire).hexdigest(),
                                 request=expected["after"]["request"],
                                 total=tokens+expected["after"]["request"])
        reports.setdefault("formats", {})[key] = formats
        reports.setdefault("balance", {})[key] = balance(
            enc, formats, answers, expected["after"], evidence, cap)
    for name, rows in reports.items():
        assert len(rows) == 36
        (out/(name+".json")).write_bytes(encode(rows))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    run(*(Path(x) for x in sys.argv[1:]))
