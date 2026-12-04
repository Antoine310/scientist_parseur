"""Audit the remaining writer pairs after the FLUSH_WB contract."""
from collections import Counter

from scripts.oracle_non_selection_literal_mux_pr168 import fingerprint
from scripts.oracle_writer_nested_case_pr189 import SITES


def verify(design, contexts, previous, nested, refreshed):
    source = {r["ast_path"]: r for g in contexts["targets"] for r in g["observed_direct_sites"]}
    decisions = {(r["target"], r["early_ast_path"], r["later_ast_path"]): (i, r)
                 for i, r in enumerate(nested["items"])}
    counts, admitted, open_paths = Counter(), [], []
    for before, after in zip(previous["items"], refreshed["items"], strict=True):
        if before["semantic_status"] != "unresolved":
            assert before == after
        else:
            assert {k: v for k, v in after.items() if k not in ("semantic_receipts", "semantic_status")} == {
                k: v for k, v in before.items() if k not in ("semantic_receipts", "semantic_status")}
            target, early = before["target"], before["evidence_ast_path"]
            later = next(before[k] for k in ("first_ast_path", "second_ast_path") if before[k] != early)
            source_a, source_b = [source[p] for p in (early, later)]
            a, b = [v["source"]["line"] for v in (source_a, source_b)]
            index, receipt = decisions.pop((target, early, later))
            assert receipt["prior_receipts"] == before["semantic_receipts"] == after["semantic_receipts"][:-1]
            link = after["semantic_receipts"][-1]
            expected = a in (285, 1022) and b in SITES
            assert link["contract"] == 189 and link["item_index"] == index
            if expected:
                assert after["semantic_status"] == link["status"] == "qualified_local"
                assert "candidate" in receipt and "reason" not in link
                admitted.append([a, b])
            else:
                assert after["semantic_status"] == link["status"] == "unresolved"
                assert link["reason"] == receipt["reason"]
                assert source_b["ancestry"]["controls"][0]["item_index"] == 5
                open_paths.append([target, early, later])
        counts[after["semantic_status"]] += 1
    assert not decisions and counts == refreshed["semantic_counts"]
    assert refreshed["pair_count"] == previous["pair_count"]
    assert refreshed["new_historical_edges"] == 0 and not refreshed["historical_graph_promoted"]
    if design == "core":
        assert counts == {"qualified_local": 38, "unresolved": 78, "excluded_exact_elaboration": 86,
                          "not_evaluated_for_this_syntax": 2213}
        assert sorted(admitted) == sorted([a, b] for a in (285, 1022) for b in SITES)
        assert fingerprint(open_paths) == "d1c515f7e09a802dbf82d643cd3b7a00f67534d7d2b27b9c2347fa0ebcbce405"
    else:
        assert design == "alu" and not counts
    return {"pair_count": refreshed["pair_count"], "semantic_counts": dict(counts),
            "residual_sha256": fingerprint(open_paths)}
