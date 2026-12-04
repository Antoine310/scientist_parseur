"""Profile the exact DECODE obligations without emitting a semantic verdict."""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from scripts.oracle_non_selection_literal_mux_pr168 import dereference, fingerprint
from scripts.run_non_selection_fill_pr160 import sibling_case
from scripts.run_non_selection_literals_pr157 import load


EARLY_CASE = {562: 1, 566: 1, 569: 1, 577: 2, 583: 3, 589: 4, 595: 5,
              601: 6, 603: 6, 614: 7, 627: -1}
LATE_CASE = {681: 0, 686: 1, 691: 2, 696: 3, 701: -1}


def projected_dispatch_counts():
    """Enumerate dispatch labels under stable inputs and one-hot-zero premises."""
    observed = Counter()
    for values in product((False, True), repeat=13):
        (jump, ebreak, wfi, ecall, fence, mret, uret, dret, csr, load,
         illegal, force_debug, branch) = values
        first = [jump, ebreak, wfi, ecall, fence, mret or uret or dret, csr, load]
        second = [illegal or ecall, not force_debug and ebreak, mret or uret, branch]
        if sum(second) > 1:
            continue
        if illegal:
            a = -2
        elif sum(first) <= 1:
            a = first.index(True) if any(first) else -1
        else:
            continue
        b = second.index(True) if any(second) else -1
        observed[a, b] += 1
    return observed


def nodes(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from nodes(child)
    elif isinstance(value, list):
        for child in value:
            yield from nodes(child)


def dispatch_profile(ast, regions):
    (head, follow, parent, process), = regions
    labels = []
    for path in (head, follow):
        case = dereference(ast, path)
        assert case["condition"] == "Normal"
        labels.append({n["symbol"] for item in case["items"] for n in nodes(item["expressions"])
                       if n.get("kind") == "NamedValue"})
    common = labels[0] & labels[1]
    syntax = list(nodes(dereference(ast, parent)))
    assignments = [n for n in syntax if n.get("kind") == "Assignment"]
    direct = [n["left"]["symbol"] for n in assignments if n["left"].get("kind") == "NamedValue"]
    shared_names = sorted(symbol.split(" ", 1)[1] for symbol in common)
    assert shared_names == ["ebrk_insn_i", "ecall_insn_i", "mret_insn_i", "uret_insn_i"]
    assert tuple(map(len, labels)) == (10, 7) and len(assignments) == 48 and len(direct) == 42
    assert not common.intersection(direct)
    selected = [n["left"] for n in assignments if n["left"].get("kind") != "NamedValue"]
    assert all(n["kind"] == "ElementSelect" and n["value"]["kind"] == "NamedValue" for n in selected)
    selected_targets = {n["value"]["symbol"] for n in selected}
    assert [symbol.split(" ", 1)[1] for symbol in selected_targets] == ["hwlp_dec_cnt_o"]
    assert not common.intersection(selected_targets)
    owner = dereference(ast, process.rsplit("/members/", 1)[0])
    ports = {n["internalSymbol"] for n in owner["members"]
             if n.get("kind") == "Port" and n.get("direction") == "In"}
    assert common <= ports
    return {
        "case_ast_paths": [head, follow], "common_parent_ast_path": parent,
        "distinct_label_reads": list(map(len, labels)), "shared_label_reads": shared_names,
        "assignments": len(assignments), "direct_named_assignments": len(direct),
        "shared_reads_are_input_ports": True, "non_direct_target": "hwlp_dec_cnt_o",
        "explicit_writes_to_shared_label_reads": 0, "read_stability": "not_proven",
    }


def profile(ast, context, catalogue):
    sites = {r["ast_path"]: r for g in context["targets"] for r in g["observed_direct_sites"]}
    rows, routes, origins = [], Counter(), Counter()
    direct_paths = Counter()
    shared_regions = set()
    excluded_in_projection = []
    observed_dispatch = projected_dispatch_counts()
    late_writers = Counter()
    for row in catalogue["items"]:
        if row["semantic_status"] != "unresolved":
            continue
        early = row["evidence_ast_path"]
        late = next(row[k] for k in ("first_ast_path", "second_ast_path") if row[k] != early)
        first, second = [sites[path] for path in (early, late)]
        ancestry = [r["ancestry"]["controls"] for r in (first, second)]
        assert ancestry[1][0]["item_index"] == 5
        route = tuple(tuple(dereference(ast, choice["selector_ast_path"])["source_line_start"]
                            for choice in controls if choice["kind"] == "Case") for controls in ancestry)
        routes[route] += 1
        origins[first["source"]["line"]] += 1
        late_writers[second["source"]["line"]] += 1
        preceding, following = first["source"]["line"], second["source"]["line"]
        if preceding != 285:
            before = -2 if preceding == 535 else EARLY_CASE[preceding]
            after = LATE_CASE[following]
            first_cases, second_cases = [[c for c in controls if c["kind"] == "Case"] for controls in ancestry]
            assert second_cases[-1].get("item_index", -1) == after
            if before == -2:
                assert len(first_cases) == 1
            else:
                assert len(first_cases) == 2 and first_cases[-1].get("item_index", -1) == before
            if (before, after) not in observed_dispatch:
                excluded_in_projection.append([preceding, following])
        left, right = early.split("/"), late.split("/")
        i = next(i for i, (l, r) in enumerate(zip(left, right)) if l != r)
        assert left[i - 1] == "list"
        parent_path = "/".join(left[:i - 1])
        parent = dereference(ast, parent_path)
        if route == ((330, 541), (330, 677)):
            cases = [next(c["ast_path"] for c in reversed(v) if c["kind"] == "Case") for v in ancestry]
            shared_regions.add((*cases, parent_path, first["ancestry"]["process_ast_path"]))
        assert parent["kind"] in ("List", "StatementList")
        out = parent["source_line_start"], int(left[i]), int(right[i])
        assert out[1] < out[2]
        direct_paths[out] += 1
        rows.append([row["target"], early, late])
    residue = fingerprint(rows)
    assert len(rows) == 78 and residue == "d1c515f7e09a802dbf82d643cd3b7a00f67534d7d2b27b9c2347fa0ebcbce405"
    assert routes == {
        ((330, 541), (330, 677)): 55, ((330,), (330, 677)): 5,
        ((), (330, 541)): 11, ((), (330, 677)): 5, ((), (330,)): 2,
    }
    assert direct_paths == {(529, 0, 1): 60, (257, 17, 38): 18}
    assert len(excluded_in_projection) == 34
    return {
        "residual_sha256": residue, "total": len(rows),
        "case_selector_line_routes": [[*route, count] for route, count in sorted(routes.items())],
        "diverging_statement_lists": [[*key, count] for key, count in sorted(direct_paths.items())],
        "early_lines": dict(sorted(origins.items())), "late_lines": dict(sorted(late_writers.items())),
        "shared_case_labels": dispatch_profile(ast, shared_regions),
        "scope": "decode_writer_obligations_syntax_only",
        "projection_only": {
            "assumptions": ["shared_instruction_inputs_fixed", "one_hot_zero_when_each_case_is_evaluated"],
            "incompatible_line_pairs": sorted(excluded_in_projection),
            "remaining_checks": "prefix_if_guards_read_stability_and_producer_contract",
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--reports-root", type=Path, required=True)
    args = parser.parse_args()
    reference = load(args.reference)
    assert reference["status"] == "passed"
    folder = Path(reference["core_reference_report"]).resolve().parent / "static"
    hashes = {key: file_sha(folder / key) for key in INPUTS}
    context, _ = sibling_case(args.reports_root, 178, "core", hashes)
    catalog, _ = sibling_case(args.reports_root, 190, "core", hashes)
    print(json.dumps(profile(read_ast(folder / INPUTS[0]), context, catalog), indent=2))


def verify(design, ast, context, catalogue, report):
    source = {r["ast_path"]: r["source"]["line"]
              for g in context["targets"] for r in g["observed_direct_sites"]}
    outstanding = {}
    for pair in catalogue["items"]:
        if pair["semantic_status"] == "unresolved":
            early = pair["evidence_ast_path"]
            later = next(pair[k] for k in ("first_ast_path", "second_ast_path") if pair[k] != early)
            outstanding[pair["target"], early, later] = True
    stats, examined, incompatible = Counter(), [], []
    counts = projected_dispatch_counts()
    for row in report["items"]:
        target, early, later = [row[k] for k in ("target", "early_ast_path", "later_ast_path")]
        outstanding.pop((target, early, later))
        a, b = source[early], source[later]
        if a == 285:
            assert row["status"] == "outside_contract" and "reason" in row
        else:
            assert row["model"] == 0
            before, after = (-2 if a == 535 else EARLY_CASE[a]), LATE_CASE[b]
            hits = counts[before, after]
            assert (row["early_arm"], row["later_arm"], row["projection_valuations"]) == (before, after, hits)
            assert row["status"] == ("still_open" if hits else "incompatible_under_premises")
            examined.append([target, early, later, hits])
            if not hits:
                incompatible.append([a, b])
        stats[row["status"]] += 1
    assert not outstanding and stats == report["counts"]
    assert report["historical_graph_promoted"] is False and report["new_historical_edges"] == 0
    assert all(report[k] == "not_proven" for k in ("priority", "cpu_reachability", "timing"))
    assert report["premises"] == ["defined_binary_values", "shared_input_values_fixed_within_invocation",
                                  "at_most_one_true_label_per_evaluated_case"]
    if design == "core":
        prepared = profile(ast, context, catalogue)
        assert sorted(incompatible) == prepared["projection_only"]["incompatible_line_pairs"]
        model, = report["models"]
        assert [model[k] for k in ("first_case", "second_case")] == prepared["shared_case_labels"]["case_ast_paths"]
        assert model["parent"] == prepared["shared_case_labels"]["common_parent_ast_path"]
        ports = {dereference(ast, path)["name"] for path in model["shared_ports"].values()}
        assert ports == {*prepared["shared_case_labels"]["shared_label_reads"], "illegal_insn_i"}
        assert len(model["inputs"]) == 13
        assert stats == {"outside_contract": 18, "still_open": 26, "incompatible_under_premises": 34}
    else:
        assert design == "alu" and not report["models"] and not stats
    return {"counts": dict(stats), "examined_sha256": fingerprint(examined)}
