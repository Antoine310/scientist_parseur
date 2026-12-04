"""Audit the new guard receipts and replay the unchanged catalogue fields."""
from collections import Counter

from scripts.oracle_non_selection_literal_mux_pr168 import fingerprint


def verify(design, previous, composed, initial, report):
    assert report["schema_version"] == 2 and previous["schema_version"] == 1
    assert {k: v for k, v in report.items() if k not in ("schema_version", "items", "guard_counts")} == {
        k: v for k, v in previous.items() if k not in ("schema_version", "items")}
    rows = {}
    for number, stage in ((192, composed), (193, initial)):
        for i, receipt in enumerate(stage["items"]):
            if receipt["status"] == "outside_contract":
                continue
            key = receipt["target"], receipt["early_ast_path"], receipt["later_ast_path"]
            assert key not in rows
            rows[key] = {"contract": number, "item_index": i, "status": receipt["status"],
                         "guard_valuations": receipt["guard_valuations"], "premises": stage["premises"]}
    counts, signatures, unresolved = Counter(), [], []
    for old, new in zip(previous["items"], report["items"], strict=True):
        assert old == {k: v for k, v in new.items() if k != "guard_evidence"}
        if old["semantic_status"] != "unresolved":
            assert "guard_evidence" not in new
            continue
        a = old["evidence_ast_path"]
        b = next(old[k] for k in ("first_ast_path", "second_ast_path") if old[k] != a)
        key = old["target"], a, b
        evidence = rows.pop(key)
        assert new["guard_evidence"] == evidence
        counts[evidence["status"]] += 1
        signatures.append([*key, evidence["contract"], evidence["status"], evidence["guard_valuations"]])
        unresolved.append(list(key))
    assert not rows and counts == report["guard_counts"]
    if design == "core":
        assert counts == {"incompatible_under_premises": 42, "model_witness": 36}
        assert len(unresolved) == 78
        assert fingerprint(unresolved) == "d1c515f7e09a802dbf82d643cd3b7a00f67534d7d2b27b9c2347fa0ebcbce405"
    else:
        assert design == "alu" and not unresolved
    return {"guard_counts": dict(counts), "guard_evidence_sha256": fingerprint(signatures),
            "residual_sha256": fingerprint(unresolved)}
