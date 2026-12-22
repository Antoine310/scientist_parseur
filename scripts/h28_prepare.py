"""Create the frozen H28 public diagnostics locally. No inference and no reserve access."""
from collections import Counter
from pathlib import Path
import sys
from time import perf_counter_ns

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from scripts.h28_audit import compare, verify
from scripts.h28_chains import bind, simulate
from scripts.h28_contexts import (CATALOGUES, LEXICAL, PAIRS, RANGES, SHARED, digest, local,
                                  metadata, render, replacements)
from scripts.h28_oracle import answers
from scripts.h28_questions import cross_questions, instruction
from scripts.lot6_build import protocol
from scripts.lot7_reserve import RECEIPT_SHA, public


def reserve():
    info = public()
    future = protocol()["future"]
    counts = {k: info[k] for k in ("families", "configurations", "questions", "abstentions")}
    require(counts == dict(families=12, configurations=24, questions=72, abstentions=24)
            and future["status"] == "blocked", "unexpected reserve")
    return dict(public_counts=counts, receipt=RECEIPT_SHA, private_opened=False, future=future)


def schedule(cases):
    rows = []
    for passage in (1, 2):
        for i, (name, entry) in enumerate(sorted(cases.items())):
            arms = entry["order"]
            shift = i % len(arms)
            order = arms[shift:]+arms[:shift]
            for arm in (order if passage == 1 else reversed(order)):
                rows.append(dict(case=name, arm=arm, passage=passage, sha256=entry["arms"][arm]["sha256"]))
    return rows


def summarize(cases):
    result = {}
    for panel in sorted({v["panel"] for v in cases.values()}):
        group = [v for v in cases.values() if v["panel"] == panel]
        costs = {}
        for arm in group[0]["order"]:
            values = [v["arms"][arm]["input_tokens"] for v in group]
            costs[arm] = dict(total=sum(values), largest=max(values),
                              over={str(n): sum(c > n for c in values) for n in (8192, 32768, 65536)})
        result[panel] = dict(questions=len(group), arms=costs)
    return result


def emit(folder, enc, name, panel, question, views, fallback):
    cross = panel not in ("pilot", "cpu")
    order = "ABPQ" if cross else "ABRF"
    require(set(views) == set(order), "unexpected treatment")
    prefix = instruction(name, question, cross).encode()
    records = {}
    for arm in order:
        msg = prefix+views[arm].encode()
        pin = digest(msg)
        path = folder/(pin+".txt")
        if path.exists():
            require(fallback and arm == "F" and path.read_bytes() == msg, "unexpected duplicate")
        else:
            with path.open("xb") as target:
                target.write(msg)
        records[arm] = dict(sha256=pin, bytes=len(msg), input_tokens=len(enc.encode_ordinary(msg.decode())))
    return dict(panel=panel, instruction=digest(prefix), order=order, arms=records, fallback=fallback)


def run(reports, cv32, cva6, ranks, pairs, shared, lexical, out):
    out.mkdir()
    folder = out/"messages"
    folder.mkdir()
    times = Counter()
    start = perf_counter_ns()
    gates = reserve()
    enc = tokenizer(ranks)
    times["startup_ns"] = perf_counter_ns()-start
    start = perf_counter_ns()
    cases, chains = {}, {}
    for name, panel, question, views, fallback in local(pairs):
        cases[name] = emit(folder, enc, name, panel, question, views, fallback)
    times["local_ns"] = perf_counter_ns()-start
    keys = answers()
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cva6)):
        start = perf_counter_ns()
        sources, record = bind(reports, root, stem)
        times[stem+"_binding_ns"] = perf_counter_ns()-start
        start = perf_counter_ns()
        record["observations"] = simulate(stem, sources)
        times[stem+"_simulation_ns"] = perf_counter_ns()-start
        start = perf_counter_ns()
        blocks = replacements(stem, record["configuration"], shared, lexical)
        record["substitutions"] = metadata(blocks)
        chains[stem] = record
        views = {a: render(stem, sources, blocks, a) for a in "ABPQ"}
        tasks = list(cross_questions(stem))
        compare(views, sources, blocks, {line for name, _ in tasks for line in keys[name]["lines"]})
        for name, question in tasks:
            require(name not in cases, "case collision")
            cases[name] = emit(folder, enc, name, stem, question, views, False)
        times[stem+"_packing_and_checks_ns"] = perf_counter_ns()-start
    counts = summarize(cases)
    grid = schedule(cases)
    total = sum(cases[v["case"]]["arms"][v["arm"]]["input_tokens"] for v in grid)
    manifest = dict(schema="h28_public_diagnostics_v1", cases=cases, chains=chains,
                    inputs=dict(pairs=PAIRS, catalogues=CATALOGUES, shared=SHARED, lexical=LEXICAL),
                    ranges=RANGES, keys_sha256=digest(encode(keys)), reserve=gates, schedule=grid,
                    encoding="cl100k_base", per_pass=counts, scheduled_input_tokens=total,
                    execution=dict(api_calls=0, spend_nusd=0, model=None, output_tokens=None,
                                   total_tokens=None, authorized=False))
    raw = encode(manifest)
    (out/"manifest.json").write_bytes(raw)
    start = perf_counter_ns()
    verify(out, digest(raw), enc)
    times["audit_ns"] = perf_counter_ns()-start
    (out/"times.json").write_bytes(encode(times))
    print(digest(raw), len(cases), len(grid), total, flush=True)


if __name__ == "__main__":
    run(*(Path(s).resolve() for s in sys.argv[1:]))
