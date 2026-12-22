"""Public Q7 offline transfer pilot. No provider, network or model calls."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter_ns

from rtlprep.compact_paths import expand
from rtlprep.offline_tokens import tokenizer, RANK_SHA
from scripts.q7_score import score
from scripts.q7_verify import simulate
from rtlprep import (native_hierarchy, native_bindings, native_processes, native_branches,
                     native_spans, native_macro_events, native_register_bodies, native_identifiers,
                     native_member_origin, native_delivery, native_chains, native_crossings,
                     native_scopes, signal_context, process_events, nba_decisions)
from rtlprep.census_query import file_sha
from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.operator_lookup import encode
from rtlprep.port_paths import PortPaths
from scripts.q7_cases import CASES, PINS

ROOT = Path(__file__).resolve().parents[1]/"benchmarks"/"q7"


def snapshot(top, *, single_edge=False):
    source = ROOT/(top+".sv")
    assert file_sha(source) == PINS[top]
    design = Design(ROOT/(top+".json"), top, (source,), (), ())
    ref = census(design, ROOT)
    base = design, ROOT, ref
    ports = native_bindings.bindings(design, native_hierarchy.project(design), ref)
    processes = native_processes.processes(*base)
    writes = native_spans.project(*base, ("assignment",), native_spans.assignment, "native_write_spans_v1")
    branches = native_spans.project(*base, native_branches.FAMILIES, native_branches.branch, "native_branch_spans_v1")
    names = native_identifiers.identifiers(*base)
    members = native_member_origin.recover(*base, names)
    macro = native_macro_events.recover(*base, processes)
    bodies = native_register_bodies.bodies(*base, writes, processes, macro)
    delivery = native_delivery.build(ROOT, ref, names, members, writes, bodies)
    chains = native_chains.build(*base, writes, branches)
    crossings = native_crossings.build(*base, ports, chains)
    scopes = native_scopes.build(*base, writes, branches, processes, chains)
    view = signal_context.build(ROOT, ports, crossings, delivery, chains, branches, scopes)
    timed = process_events.build(ROOT, view, processes, legacy_pairs_only=not single_edge)
    return nba_decisions.build(ROOT, timed, processes, delivery)


def question(top, level, rows):
    signals = ["u", "v", "result"][:level]
    if top == "delta":
        context = "Combinatoire. Vecteurs (data,sub,flip,clip)."
    else:
        context = ("Initialement u=0, result=15. Vecteurs (data,wipe,load,neg,fire), "
                   "un par front montant commun de clk, entrées stables. Lire après chaque mise à jour et stabilisation.")
    return (f"{top}. {context} Données et résultats non signés sur 4 bits. "
            f"Stimuli {encode(rows).decode()}. Pour chaque vecteur donner {','.join(signals)} "
            "dans cet ordre, en concaténant les vecteurs. Une entrée null représente deux exécutions "
            "binaires possibles. Rendre null exactement aux positions de résultat non uniques. "
            'Répondre uniquement en JSON {"answer":[...],"citations":[...]}. Valeurs décimales. '
            "Citer sans doublon au moins une ligne d'affectation de y par étage demandé, "
            "sans autre ligne. Les coordonnées span commencent par [fichier,ligne,colonne]. "
            'Si les éléments manquent, répondre {"abstain":true}.')


def raw(top, stages, full):
    lines = (ROOT/(top+".sv")).read_text().splitlines()
    result = []
    module = 0
    for i, line in enumerate(lines, 1):
        if line.startswith("module "):
            module += 1
        if full or module <= stages or module == 4:
            result.append(f"{i} {line}")
    assert module == 4
    return "\n".join(result)


def package(graph, top, stages, mode):
    pages, controls, outputs, decisions = [], [], [], []
    offset = 0
    while offset is not None:
        page = graph.query("x", "port", top+".a", depth=2*stages, offset=offset,
                           conditions=True, limit=7, presentation=mode)
        assert not page["truncated"] and page["paths"] and page["page_status"] != "budget"
        pages.append(page)
        offset = page["next_offset"]
    for child in "abc"[:stages]:
        path = top+"."+child
        for row in graph.rows.values():
            if row["instance"] == path and row["port"] not in ("x", "y"):
                controls.append(graph.view.query(row["port"], "port", path))
        output = graph.view.query("y", "port", path, detail=True)
        outputs.append(output)
        for key, w in output["facts"][path].items():
            if w["operator"] == "<=":
                decisions.append(graph.view.decision(path, int(key)))
    return dict(paths=pages, controls=controls, outputs=outputs, decisions=decisions)


def review(standard, auto, witnesses, *, single_edge=False):
    restored = dict(auto, paths=[expand(p) if "format" in p else p for p in auto["paths"]])
    assert encode(restored) == encode(standard)
    gaps = []
    for output, lines in zip(standard["outputs"], witnesses, strict=True):
        p = output["items"][0]["instance"]
        writes = output["facts"][p].values()
        assert sorted(w["span"][0][1] for w in writes) == lines
        for w in writes:
            assert w["lhs"] == ["y"] and w["guards"] and w["guard_status"] == "if_view_only"
            if w["operator"] == "<=" and w["timing"]["status"] != "edge_nba_if_reached":
                gaps.append([p, w["span"][0][1], w["timing"]["status"]])
    status = "local_paths" if single_edge else "not_in_view"
    assert all(r["status"] == status for r in standard["decisions"])
    return gaps


def prepare(top, out, enc, single_edge):
    start = perf_counter_ns()
    data = snapshot(top, single_edge=single_edge)
    path = out/(top+".json")
    path.write_bytes(encode(data))
    graph = PortPaths(signal_context.SignalContext(path, file_sha(path)))
    times = dict(index_ns=perf_counter_ns()-start, views_ns={})
    records, keys = [], {}
    for i, (level, rows, expected) in enumerate(CASES[top]):
        case = top+str(i)
        stages = min(level, 3)
        witnesses = [[3, 4], [10, 11], [17, 18] if top == "delta" else [17]][:stages]
        prompt = question(top, level, rows)
        views = {}
        for arm in "FTRC":
            start = perf_counter_ns()
            if arm in "FT":
                view = raw(top, stages, arm == "F")
            else:
                view = package(graph, top, stages, "auto" if arm == "C" else "standard")
            message = prompt+"\n\n"+(view if isinstance(view, str) else encode(view).decode())
            times["views_ns"][case+arm] = perf_counter_ns()-start
            views[arm] = view
            body = message.encode()
            ident = sha256(body).hexdigest()
            (out/"messages"/(ident+".txt")).write_bytes(body)
            records.append(dict(case=case, arm=arm, message_sha256=ident, bytes=len(body),
                                input_tokens=len(enc.encode_ordinary(message))))
        gaps = review(views["R"], views["C"], witnesses, single_edge=single_edge)
        assert bool(gaps) == (top == "relay" and not single_edge)
        assert all(g[2] == "unsupported_control" for g in gaps)
        keys[case] = dict(expected=expected, witnesses=witnesses, stages=stages)
        assert score(json.dumps(dict(answer=expected, citations=[w[0] for w in witnesses])), expected,
                     witnesses, stages)["correct"]
        for record in records[-4:]:
            record.update(features=dict(family=top, level=level, stages=stages, vectors=len(rows),
                                        partial_input=any(None in row for row in rows),
                                        sequential=top == "relay", source_bytes=(ROOT/(top+".sv")).stat().st_size),
                          event_gaps=gaps if record["arm"] in "RC" else [],
                          prompt_sha256=sha256(prompt.encode()).hexdigest())
    return dict(configuration_id=data["configuration_id"], population_sha256=data["population_sha256"],
                snapshot_sha256=file_sha(path), rtl_sha256=PINS[top], records=records), keys, times


def run(ranks, out, *, single_edge=False):
    (out/"messages").mkdir(parents=True)
    enc = tokenizer(ranks)
    traces = simulate(ROOT)
    report = dict(tokenizer="tiktoken-0.12.0/cl100k_base", ranks_sha256=RANK_SHA, families={})
    if single_edge:
        report["profile"] = "q8_single_edge_v1"
    answers, times = {}, {}
    for top in CASES:
        family, keys, times[top] = prepare(top, out, enc, single_edge)
        report["families"][top] = family
        answers.update(keys)
        print(top, {a: sum(r["input_tokens"] for r in family["records"] if r["arm"] == a) for a in "FTRC"})
    (out/"manifest.json").write_bytes(encode(report))
    (out/"evaluation.json").write_bytes(encode(dict(answers=answers, traces=traces)))
    (out/"timing.json").write_bytes(encode(times))


if __name__ == "__main__":
    run(*(Path(x) for x in sys.argv[1:]))
