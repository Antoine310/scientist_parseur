from copy import deepcopy

from rtlprep import completeness
from rtlprep.completeness_reference import inventory


def design():
    signal = {"kind": "Variable", "type": "logic", "name": "q"}
    write = {"kind": "Assignment", "left": {"kind": "NamedValue", "symbol": "0 q", "type": "logic"},
             "right": {"kind": "IntegerLiteral", "type": "bit[0:0]", "value": "1'b0"}, "isNonBlocking": False}
    scope = {"kind": "GenerateBlock", "name": "off", "isUninstantiated": True, "members": [deepcopy(signal)]}
    members = [signal, {"kind": "ContinuousAssign", "assignment": write}, scope]
    top = {"kind": "Instance", "name": "top", "body": {"name": "top", "members": members}}
    return {"design": {"kind": "Root", "members": [top]}}


def test_removed_projection_receipt_is_an_omission_at_the_same_denominator():
    ast = design()
    rows, objects, _, _ = inventory(ast, "top", "config", str)
    views, traces, errors = completeness.project(ast, "top")
    assert not errors
    original, stats, unmatched = completeness.reconcile(rows, objects, views, traces)
    assert unmatched == 0
    assert stats["assignment"]["representation"]["represented"] == 1
    assert stats["variable"]["representation"]["outside_scope"] == 1
    assert all(r["semantic_fidelity"]["status"] != "qualified" for r in original)
    traces["graph"].clear()
    cleared, new, _ = completeness.reconcile(rows, objects, views, traces)
    assert [r["id"] for r in original] == [r["id"] for r in cleared]
    assert stats["assignment"]["in_scope"] == new["assignment"]["in_scope"] == 1
    assert new["assignment"]["representation"]["omitted"] == 1


def test_index_refusal_preserves_the_reference_population(monkeypatch):
    ast = design()
    first, _ = completeness.measure(ast, "top", "config", str)

    def refuse(*args, **kwargs):
        raise ValueError("unsupported fixture")

    monkeypatch.setattr(completeness, "build_index", refuse)
    rejected, views = completeness.measure(ast, "top", "config", str)
    assert not views
    assert rejected["reference_population_sha256"] == first["reference_population_sha256"]
    assert rejected["view_errors"]["index"] == "unsupported fixture"
    assert rejected["families"]["instance"]["representation"]["unassessed"] == 1
    assert rejected["families"]["instance"]["representation"]["omitted"] == 0


def test_snapshot_identity_is_canonical_and_configuration_specific():
    ast = design()
    original, *_ = inventory(ast, "top", "first", str)
    repeated, *_ = inventory(deepcopy(ast), "top", "first", str)
    different, *_ = inventory(ast, "top", "second", str)
    assert original == repeated
    assert {r["id"] for r in original}.isdisjoint(r["id"] for r in different)
