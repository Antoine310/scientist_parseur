from scripts.check_shared_context import repetition


def test_repetition_respects_instance_slot_and_variant():
    page = {"facts": {"a": {"1": True, "2": True}, "b": {"1": True}}}
    extra = {"facts": {"a": {"1": 1, "2": True}}}
    assert repetition([page, page], [extra, {"status": "absent"}]) == dict(
        paths=6, endpoints=2, unique=4, repeated=4, shared_distinct=1, variant_sites=1, sites=3)
