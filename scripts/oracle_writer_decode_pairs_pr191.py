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


def profile(ast, context, catalogue):
    sites = {r["ast_path"]: r for g in context["targets"] for r in g["observed_direct_sites"]}
    rows, routes, origins = [], Counter(), Counter()
    direct_paths = Counter()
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
        parent = dereference(ast, "/".join(left[:i - 1]))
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
