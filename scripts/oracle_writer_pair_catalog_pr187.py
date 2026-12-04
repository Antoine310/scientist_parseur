"""Reconcile pair dispositions using pinned source oracles and raw report pointers."""
from collections import Counter

from scripts.oracle_non_selection_literal_mux_pr168 import fingerprint
from scripts.oracle_writer_case_guards_pr182 import SITE_ARM
from scripts.oracle_writer_nested_if_pr183 import OBSERVED
from scripts.oracle_writer_parameter_guards_pr184 import expected_blockers
from scripts.oracle_writer_if_chains_pr185 import SITES as SCALAR_SITES
from scripts.oracle_writer_composed_if_pr186 import SITES as COMPOSED_SITES


def expected(first_line, second_line):
    if first_line == 285 and second_line in SITE_ARM:
        return "qualified_local", 182
    if (first_line, second_line) in OBSERVED:
        return "qualified_local", 183
    if expected_blockers(first_line, second_line):
        return "excluded_exact_elaboration", 184
    if first_line == 285 and second_line in SCALAR_SITES:
        return "qualified_local", 185
    if first_line == 285 and second_line in COMPOSED_SITES:
        return "qualified_local", 186
    return "unresolved", None


def source_partition(targets, structural):
    by_target = {g["target"]: {r["ast_path"]: r for r in g["observed_direct_sites"]}
                 for g in targets["targets"]}
    states, leftover, controls = Counter(), [], Counter()
    for group in structural["targets"]:
        target = group["target"]
        for pair in group["pairs"]:
            if pair["relation"] != "ordered_statement_list_if_both_execute":
                continue
            early = pair["evidence_ast_path"]
            later = next(pair[k] for k in ("first_ast_path", "second_ast_path") if pair[k] != early)
            a, b = [by_target[target][p] for p in (early, later)]
            outcome, contract = expected(a["source"]["line"], b["source"]["line"])
            states[outcome, contract] += 1
            if outcome == "unresolved":
                leftover.append([target, early, later])
                controls[b["ancestry"]["controls"][0]["item_index"]] += 1
    return states, fingerprint(leftover), dict(controls)
