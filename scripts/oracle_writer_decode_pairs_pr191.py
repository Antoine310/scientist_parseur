"""Profile the exact DECODE obligations without emitting a semantic verdict."""
import argparse
from collections import Counter
import json
from pathlib import Path

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from scripts.oracle_non_selection_literal_mux_pr168 import dereference, fingerprint
from scripts.run_non_selection_fill_pr160 import sibling_case
from scripts.run_non_selection_literals_pr157 import load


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
    return {
        "residual_sha256": residue, "total": len(rows),
        "case_selector_line_routes": [[*route, count] for route, count in sorted(routes.items())],
        "diverging_statement_lists": [[*key, count] for key, count in sorted(direct_paths.items())],
        "early_lines": dict(sorted(origins.items())), "late_lines": dict(sorted(late_writers.items())),
        "shared_case_labels": dispatch_profile(ast, shared_regions),
        "scope": "decode_writer_obligations_syntax_only",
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
