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


def verify(design, contexts, structural, stages, catalog):
    sources = {r["ast_path"]: r for g in contexts["targets"] for r in g["observed_direct_sites"]}
    source_states, residual, branch_counts = source_partition(contexts, structural)
    syntax_counts = Counter()
    seen, signatures, unresolved_paths = {}, [], []
    for row in catalog["items"]:
        citation = row["syntax_receipt"]
        assert citation["contract"] == 181
        group = structural["targets"][citation["target_index"]]
        pair = group["pairs"][citation["pair_index"]]
        assert row["target"] == group["target"] and all(row[k] == v for k, v in pair.items())
        key = citation["target_index"], citation["pair_index"]
        assert key not in seen
        seen[key] = pair["relation"]
        if pair["relation"] != "ordered_statement_list_if_both_execute":
            assert row["semantic_status"] == "not_evaluated_for_this_syntax" and row["semantic_receipts"] == []
            syntax_counts[row["semantic_status"]] += 1
            continue
        target = row["target"]
        early = pair["evidence_ast_path"]
        late = next(pair[k] for k in ("first_ast_path", "second_ast_path") if pair[k] != early)
        a, b = [sources[p]["source"]["line"] for p in (early, late)]
        disposition, terminal = expected(a, b)
        assert row["semantic_status"] == disposition
        expected_stages = list(range(182, (terminal or 186) + 1))
        assert [x["contract"] for x in row["semantic_receipts"]] == expected_stages
        for link in row["semantic_receipts"]:
            stage = link["contract"]
            indexed = stages[stage]["items"][link["item_index"]]
            assert (indexed["target"], indexed["early_ast_path"], indexed["later_ast_path"]) == (target, early, late)
            if stage == terminal:
                assert link["status"] == disposition and "reason" not in link
                if stage == 184:
                    assert indexed["status"] == "excluded_for_exact_elaboration" and indexed["blockers"]
                else:
                    assert "candidate" in indexed and "reason" not in indexed
            else:
                assert link["status"] == "unresolved"
                assert link["reason"] == ("no_exact_parameter_blocker" if stage == 184 else indexed["reason"])
                if stage == 184:
                    assert indexed["status"] == "unresolved" and not indexed["blockers"]
        syntax_counts[disposition] += 1
        if disposition == "unresolved":
            unresolved_paths.append([target, early, late])
        signatures.append([target, early, late, disposition, terminal])
    assert len(seen) == catalog["pair_count"] == structural["pair_count"]
    assert fingerprint(unresolved_paths) == residual and catalog["semantic_counts"] == syntax_counts
    assert catalog["new_historical_edges"] == 0 and not catalog["historical_graph_promoted"]
    assert all(catalog[k] == "not_proven" for k in ("cpu_reachability", "priority", "timing"))
    if design == "core":
        assert source_states == {("qualified_local", 182): 8, ("qualified_local", 183): 7,
                                 ("qualified_local", 185): 5, ("qualified_local", 186): 2,
                                 ("excluded_exact_elaboration", 184): 86, ("unresolved", None): 94}
        assert residual == "22aa654850633e99df82a7a02ae7606625abd7e69024c047c0e78185f34beb8f"
        assert branch_counts == {5: 78, 10: 16}
        assert syntax_counts["not_evaluated_for_this_syntax"] == 2213
        assert fingerprint(signatures) == "5f9abf22b4d49fd3c370e1d2e8f2b1961084220ddd422056c7d940d2502327ec"
    else:
        assert design == "alu" and not source_states and not syntax_counts and not branch_counts
    return {"pair_count": len(seen), "semantic_counts": dict(syntax_counts),
            "residual_sha256": residual, "residual_case_item_counts": branch_counts,
            "ordered_disposition_sha256": fingerprint(signatures)}
