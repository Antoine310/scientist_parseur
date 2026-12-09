import json

import pytest

from scripts.select_evidence_task_context import load_case, run, select


def test_named_design_inventory_preserves_scopes_and_refusals(tmp_path):
    result = run(tmp_path / "out")["questions"]
    assert sum(len(row["selected_item_ids"]) for row in result.values()) == 38
    assert sum(row["answerable_support_covered"] for row in result.values()) == 5
    assert not result["cv32_retirement_cycle"]["answerable_support_covered"]
    assert len(result["cv32_retirement_cycle"]["omitted_item_ids"]) == 8


def test_design_names_are_explicit_and_budget_refusal_is_whole():
    _, _, _, catalog = load_case("shared_cpu_memory")
    designs, raw = select(catalog, "How does IbeX behave?")
    assert designs == ["Ibex"] and len(json.loads(raw)["items"]) == 4
    designs, raw = select(catalog, "How does libex-related logic behave?")
    assert not designs and len(json.loads(raw)["items"]) == 10
    with pytest.raises(ValueError, match="whole selection exceeds"):
        select(catalog, "Ibex", max_bytes=128)
