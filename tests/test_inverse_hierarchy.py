import json
import shutil

import pytest

from rtlprep.index import SOURCE_FINGERPRINT_SCOPE
from rtlprep.inverse_hierarchy import instances_of
from scripts.check_inverse_hierarchy import profiles, verify


def example():
    root = dict(name="t", module="t", path="t", parent=None)
    source = dict(file="cell.sv", line=4, column=8)
    leaves = [dict(path=f"t.g[{i}].u", name="u", parent="t", module="cell",
                   source=source.copy(), generate_scopes=[f"g[{i}]"]) for i in (1, 0)]
    return dict(schema_version=1, top="t", source_fingerprint_scope=SOURCE_FINGERPRINT_SCOPE,
                instances=[root, *leaves], modules=[dict(name="t", instance_paths=["t"]),
                dict(name="cell", instance_paths=[leaf["path"] for leaf in leaves])])


def test_pages_and_unknowns():
    data = example()
    a = instances_of(data, "cell", limit=1)
    assert a["next_offset"] == 1 and a["summary"]["anchored_locations"] == 1
    assert a["items"][0]["path"] == "t.g[0].u"
    b = instances_of(data, "cell", offset=1, snapshot=a["snapshot_sha256"])
    assert b["items"][0]["path"] == "t.g[1].u" and b["next_offset"] is None
    data["instances"].reverse()
    assert instances_of(data, "cell")["items"] == a["items"]+b["items"]
    with pytest.raises(ValueError, match="snapshot"):
        instances_of(data, "cell", offset=1, snapshot=a["snapshot_sha256"])
    data["instances"][0]["source"]["line"] = None
    assert instances_of(data, "cell")["summary"]["incomplete_locations"] == 1
    assert instances_of(data, "Cell")["summary"]["status"] == "not_in_index"
    assert instances_of(data, "t")["items"][0]["source"] is None


@pytest.mark.parametrize("opts", [dict(limit=0), dict(limit=True), dict(offset=-1),
                                  dict(offset=1), dict(offset=3), dict(snapshot="bad")])
def test_bad_page(opts):
    with pytest.raises(ValueError):
        instances_of(example(), "cell", **opts)


@pytest.mark.parametrize("mutation", ["duplicate", "membership", "cycle", "orphan",
                                      "scope", "column", "version", "missing"])
def test_invalid_index(mutation):
    data = example()
    leaf = data["instances"][1]
    if mutation == "duplicate":
        data["instances"].append(leaf)
    elif mutation == "membership":
        data["modules"][1]["instance_paths"].pop()
    elif mutation == "cycle":
        leaf["parent"] = leaf["path"]
    elif mutation == "orphan":
        leaf.update(parent="t.g[1]", generate_scopes=[])
    elif mutation == "scope":
        leaf["generate_scopes"] = []
    elif mutation == "column":
        leaf["source"]["column"] = True
    elif mutation == "missing":
        data["modules"].pop()
    else:
        data["schema_version"] = True
    with pytest.raises(ValueError):
        instances_of(data, "cell")


def test_budget():
    data = example()
    for leaf in data["instances"][1:]:
        leaf["source"]["file"] = "x"*150000
    assert instances_of(data, "cell")["next_offset"] == 1
    data["instances"][2]["source"]["file"] *= 2
    with pytest.raises(ValueError, match="byte limit"):
        instances_of(data, "cell")


@pytest.mark.skipif(not shutil.which("slang"), reason="slang unavailable")
def test_native_profiles():
    previous = None
    for extra, path, _ in profiles():
        verify(extra, path)
        index = json.loads(path.read_bytes())
        if previous:
            with pytest.raises(ValueError, match="snapshot"):
                instances_of(index, "store_bit", offset=1, snapshot=previous)
        previous = instances_of(index, "store_bit")["snapshot_sha256"]


def test_impact_root_unknown_and_branches():
    from rtlprep.inverse_hierarchy import structural_impact
    data = example()
    root = structural_impact(data, "t")
    unknown = structural_impact(data, "ghost")
    assert root["known"] == unknown["known"] == 0
    assert root["summary"]["origins"] == 1 and unknown["summary"]["origins"] == 0
    assert root["summary"]["status"] != unknown["summary"]["status"]
    data["instances"][2]["source"] = None
    page = structural_impact(data, "cell", depth=1)
    assert page["known"] == 2 and page["summary"]["distinct_ancestors"] == 1
    assert page["items"][0]["via"] is None
    assert all(r["ancestor"] == "t" and r["boundary"] == "root" for r in page["items"])
    assert page["summary"]["functional_effect"] == "not_evaluated"


@pytest.mark.parametrize("depth", [0, -1, 129, True, 1.0, "2"])
def test_invalid_depth(depth):
    from rtlprep.inverse_hierarchy import structural_impact
    with pytest.raises(ValueError, match="depth"):
        structural_impact(example(), "cell", depth=depth)


@pytest.mark.skipif(not shutil.which("slang"), reason="slang unavailable")
def test_impact_profiles_and_continuation():
    from rtlprep.inverse_hierarchy import structural_impact
    from scripts.check_structural_impact import verify as check
    for extra, path, _ in profiles():
        check(extra, path)
        index = json.loads(path.read_bytes())
        for depth in (1, 2, 128):
            full = structural_impact(index, "store_bit", depth=depth)
            offset, digest, rows = 0, None, []
            while offset is not None:
                page = structural_impact(index, "store_bit", depth=depth, limit=1,
                                         offset=offset, snapshot=digest)
                assert page["summary"] == full["summary"]
                assert page["returned"] == 1
                rows.extend(page["items"])
                offset, digest = page["next_offset"], page["snapshot_sha256"]
            assert rows == full["items"]
            assert full["summary"]["depth_frontiers"] == (2 if depth == 1 else 0)


def test_read_only_backend(tmp_path):
    from rtlprep.mcp_data import ReadOnlyRtl
    from rtlprep.inverse_hierarchy import structural_impact
    index = example()
    path = tmp_path/"index.json"
    path.write_text(json.dumps(index))
    backend = ReadOnlyRtl(index_file=path)
    path.unlink()
    assert backend.module("cell", view="instances") == instances_of(index, "cell")
    assert backend.module("cell", view="impact") == structural_impact(index, "cell")
    for args in (dict(view="bad"), dict(view="instances", depth=2),
                 dict(view="summary", snapshot_sha256="bad"), dict(depth=2),
                 dict(view="impact", offset=1), dict(view="instances", limit=True)):
        with pytest.raises(ValueError):
            backend.module("cell", **args)
