from copy import deepcopy
from pathlib import Path

import pytest

from rtlprep.evidence_catalog import load_catalog
from scripts.oracle_evidence_representation import compare
from scripts.run_evidence_representation_pilot import compact, factor, pilot, render_text

ROOT = Path(__file__).resolve().parents[1]


def test_two_frozen_context_populations_are_reproduced(tmp_path):
    out = tmp_path / "pilot"
    report = pilot(out)
    shared = report["cases"]["shared_cpu_memory"]
    single = report["cases"]["priority_encoder_single"]
    assert len(shared["item_ids"]) == 10
    assert single["item_ids"] == ["priority-encoder.extremal-selection"]
    assert shared["shared_table_entries"]["archive"] == 3
    assert single["shared_table_entries"]["archive"] == 1
    assert shared["formats"]["grouped.json"]["bytes"] < shared["formats"]["flat.json"]["bytes"]
    assert single["formats"]["grouped.json"]["bytes"] > single["formats"]["flat.json"]["bytes"]
    assert report["model_execution"] == "not_run"
    assert pilot(tmp_path / "repeat") == report


def test_referenced_subject_and_locator_values_are_preserved_exactly():
    original, _ = load_catalog(ROOT / "evidence/shared-cpu-memory-pr268.json")
    original = deepcopy(original)
    original["items"][0]["assumptions"][0] = 'Cadence observée\n"exécution", | / ='
    view = factor(original)
    assert len(compare(original, compact(original), compact(view), render_text(view).encode())) == 64


@pytest.mark.parametrize(("mutation", "reason"), [
    ("missing_archive", "unresolved archive reference"),
    ("swapped_archive", "catalog information differs"),
    ("changed_assumption", "catalog information differs"),
])
def test_two_agreeing_views_cannot_silently_change_evidence(mutation, reason):
    original, _ = load_catalog(ROOT / "evidence/shared-cpu-memory-pr268.json")
    view = deepcopy(factor(original))
    if mutation == "missing_archive":
        view["items"][0]["archive"] = 99
    elif mutation == "swapped_archive":
        a, b = view["items"][0], view["items"][-1]
        a["archive"], b["archive"] = b["archive"], a["archive"]
    else:
        view["tables"]["assumptions"][0][0] = "Unconfirmed assumption."
    with pytest.raises(ValueError, match=reason):
        compare(original, compact(original), compact(view), render_text(view).encode())


def test_factored_text_cannot_silently_omit_field():
    original, _ = load_catalog(ROOT / "evidence/shared-cpu-memory-pr268.json")
    view = factor(original)
    text = render_text(view).replace("- limits = 1\n", "", 1)
    with pytest.raises(ValueError, match="factored serializations disagree"):
        compare(original, compact(original), compact(view), text.encode())
