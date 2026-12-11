import asyncio

import pytest

from scripts.check_evidence_selection_mcp import retrieve


@pytest.mark.parametrize(("changes", "reason"), [
    ({"catalog_sha256": "wrong"}, "identity"),
    ({"next_offset": None}, "without continuation"),
    ({"next_offset": 0}, "invalid continuation"),
])
def test_mcp_page_cannot_promote_a_bad_partial_selection(changes, reason):
    async def call(query):
        assert query["limit"] == 2 and query["offset"] == 0
        return {"catalog_sha256": "fixed", "offset": 0, "total": 3,
                "items": [{"id": "p"}, {"id": "q"}], "next_offset": 2} | changes

    with pytest.raises(ValueError, match=reason):
        asyncio.run(retrieve(call, {}, "fixed"))
