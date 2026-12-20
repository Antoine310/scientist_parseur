import asyncio
from copy import deepcopy
from importlib.util import find_spec
import json

import pytest

from rtlprep.completeness_reference import digest
from rtlprep.context_delivery import Context, site_view, tool_message
from rtlprep.operator_lookup import encode
from scripts.h25_client import connect, unpack
from scripts.h25_site_reference import reconcile


def inputs():
    common = dict(configuration_id="c"*64, population_sha256="b"*64)
    sites = [["conversion", "body", [0, i+1, 3]] for i in range(24)]
    counts = dict(common, files=["source.sv"], instances={"top": {"sites": sites}})
    past = dict(common, files=[{"name": "source.sv"}], rows={"top": [
        row + ["refused/width" if i % 2 else "fixed"] for i, row in enumerate(sites)]})
    table = dict(common, items={"top": [dict(slot=i, description='é"\\\n'*4) for i in range(24)]})
    return past, counts, table


def context(tmp_path, view):
    p = tmp_path / "view"
    p.write_bytes(encode(view))
    return Context(p, digest(view))


def test_pages_and_filter(tmp_path):
    view = site_view(*inputs())
    reader = context(tmp_path, view)
    rows = view["groups"]["top"]
    assert json.loads(reader.read())["rows"] == [["top", len(rows)]]
    assert json.loads(reader.read("top", 1, True))["rows"] == rows[1:2]
    assert json.loads(reader.read("top", 0, True))["rows"] == []
    assert json.loads(reader.read("top", 24))["rows"] == []
    for maximum in range(835, 1530, 7):
        actual, cursor = [], None
        while True:
            text = reader.read("top", max_bytes=maximum, cursor=cursor)
            page = json.loads(text)
            assert len(tool_message(text)) <= maximum
            assert page["start"] == len(actual)
            cursor = page["cursor"]
            actual.extend(page["rows"])
            if not cursor:
                assert (page["stop"] == "budget" and not page["rows"]) or actual == rows
                break


@pytest.mark.parametrize("change", ["configuration", "population", "duplicate", "missing", "foreign",
                                    "status", "location", "file"])
def test_join_refuses(change):
    h, c, t = inputs()
    if change == "configuration":
        h["configuration_id"] = "elsewhere"
    elif change == "population":
        t["population_sha256"] = "elsewhere"
    elif change == "duplicate":
        t["items"]["top"].append(t["items"]["top"][1])
    elif change == "missing":
        t["items"]["top"].pop()
    elif change == "foreign":
        t["items"]["top"].append(dict(slot=25))
    elif change == "status":
        h["rows"]["top"][1][-1] = None
    elif change == "location":
        h["rows"]["top"][1][2] = [0, 3, 5]
    else:
        c["files"][0] = "other.sv"
    with pytest.raises(ValueError):
        site_view(h, c, t)


def test_refuse_foreign_cursors_budgets_and_snapshot(tmp_path):
    v = site_view(*inputs())
    reader = context(tmp_path, v)
    small = json.loads(reader.read("top", max_bytes=820))
    assert small["stop"] == "budget" and not small["rows"] and small["cursor"] is None
    token = json.loads(reader.read("top", max_bytes=1200))["cursor"]
    assert token
    for args in [dict(max_bytes=True), dict(max_bytes=1), dict(group="../elsewhere"),
                 dict(group="top", key=True), dict(key=1), dict(negatives=True),
                 dict(group="top", cursor=token), dict(group="top", cursor=token, key=1, max_bytes=1200),
                 dict(group="top", cursor=token, negatives=True, max_bytes=1200)]:
        with pytest.raises(ValueError):
            reader.read(**args)
    v["configuration_id"] = "z"*64
    with pytest.raises(ValueError, match="foreign"):
        context(tmp_path, v).read("top", max_bytes=1200, cursor=token)
    with pytest.raises(ValueError, match="snapshot"):
        Context(tmp_path / "view", "a"*64)


def test_message_truncation_reordering_and_premature_end(tmp_path):
    reader = context(tmp_path, site_view(*inputs()))
    args = dict(group="top", key=None, negatives=False, max_bytes=1400)
    query = dict(reader.base, **args)
    page = json.loads(reader.read(**args))

    def receive(message, start=0):
        return unpack(message, query, page["columns"], page["scope"], start, None)

    assert receive(tool_message(encode(page).decode()))[1]
    with pytest.raises(ValueError):
        receive(tool_message(encode(page).decode())[:-1])
    for change in [dict(stop="end", cursor=None), dict(snapshot=""), dict(rows=[]),
                   dict(rows=page["rows"][1:]), dict(total=True), dict(start=1)]:
        with pytest.raises(ValueError):
            receive(tool_message(encode(dict(page, **change)).decode()))
    with pytest.raises(ValueError):
        receive(tool_message(encode(page).decode()), len(page["rows"]))


def test_negative_reconciliation_must_match_all_three_selections():
    key = "top", 1
    row = [1, "connection", "body", None, "unresolved/x", None]
    groups = {"top": [row]}
    direct, negative = {key: [row]}, {key: row}
    assert reconcile(groups, groups, groups, direct, negative, {key})["missing_in_h23"] == 1
    for bad in [[], [row, row], [row[:4] + ["fixed", None]]]:
        changed = {"top": deepcopy(bad)}
        for indexes in [(changed, groups, direct), (groups, changed, direct), (groups, groups, {key: bad})]:
            with pytest.raises(ValueError):
                reconcile(groups, *indexes, negative, {key})


@pytest.mark.skipif(find_spec("mcp") is None, reason="optional official MCP SDK")
def test_stdio_roundtrip():
    async def run():
        view = site_view(*inputs())
        ident = {k: view[k] for k in ("view", "configuration_id", "population_sha256")}
        columns = ["slot", "family", "role", "census_location", "historical", "position_receipt"]
        async with connect(view, ident, "historical_status_only", columns) as client:
            assert await client.get("all", "top", max_bytes=1200) == view["groups"]["top"]
            assert client.stats["all"]["messages"] > 1
            for args in (dict(group="top", key=True), dict(max_bytes=1), dict(group="../rtl")):
                assert (await client.client.call_tool("rtl_context", args)).is_error

    asyncio.run(run())
