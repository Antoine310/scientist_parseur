from copy import deepcopy

import pytest

from rtlprep.completeness_delta import compare
from rtlprep.completeness_reference import digest


def snapshot(profile="default", *, add=False):
    config = {"top": "top", "profile": profile}
    key = digest(config)
    paths = ["/design/members/0", "/design/members/1"] if add else ["/design/members/0"]
    refs = [{"id": digest([key, path, "assignment"]), "family": "assignment", "ast_path": path,
             "instance_ast_path": "/design/members/0", "ast_kind": "Assignment", "source": None,
             "outside_reason": None} for path in paths]
    return {"scope": "serialized_slang_elaboration_v1", "schema_version": 1,
            "configuration": config, "configuration_id": key,
            "reference_status": "completed_for_serialized_ast", "opaque_scopes": [],
            "reference_population_sha256": digest(refs),
            "items": [{**r, "representation": "represented", "reason": "expression_projection",
                       "semantic_fidelity": {"status": "not_assessed", "evidence": []}} for r in refs]}


def test_constant_denominator_exposes_omission_in_a_separate_dimension():
    before = snapshot()
    after = deepcopy(before)
    after["items"][0].update(representation="omitted", reason="no_producer_disposition")
    result = compare(before, after)
    assert result["population"] == 1
    facts = result["families"]["assignment"]
    assert facts["representation_transitions"] == {"represented -> omitted": 1}
    assert facts["semantic_fidelity_transitions"] == {"not_assessed -> not_assessed": 1}
    assert result["changes"][0]["id"] == before["items"][0]["id"]


def test_reject_changed_configuration_population_and_row_identity():
    original = snapshot()
    with pytest.raises(ValueError, match="same elaborated configuration"):
        compare(original, snapshot("alternate"))
    with pytest.raises(ValueError, match="same reference population"):
        compare(original, snapshot(add=True))
    damaged = deepcopy(original)
    damaged["items"][0]["ast_path"] += "/fake"
    with pytest.raises(ValueError, match="completeness identity"):
        compare(original, damaged)
