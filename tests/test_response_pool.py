from scripts.check_shared_context import repetition


def test_repetition_respects_instance_slot_and_variant():
    page = {"facts": {"a": {"1": True, "2": True}, "b": {"1": True}}}
    extra = {"facts": {"a": {"1": 1, "2": True}}}
    assert repetition([page, page], [extra, {"status": "absent"}]) == dict(
        paths=6, endpoints=2, unique=4, repeated=4, shared_distinct=1, variant_sites=1, sites=3)


def test_exact_repeats_are_not_semantic_merges():
    from rtlprep.response_pool import pack

    value = {"rhs": ["x"*80, 1]}
    variant = {"rhs": ["x"*80, True]}
    data = pack([value, variant, value])
    assert data["pool"] == [value]
    assert data["answers"] == [{"$ref": 0}, variant, {"$ref": 0}]
    value["rhs"].clear()
    assert data["pool"][0]["rhs"]


def test_reject_ambiguous_values():
    import pytest
    from rtlprep.response_pool import pack

    for value in [[], [{"$ref": 4}], [{"a": [{"$ref": None}]}], [{2: "q"}], [{"v": 1.0}]]:
        with pytest.raises(ValueError):
            pack(value)
