from shutil import copytree

import pytest

from scripts.parent_panel import ROOT, sources, manifest


def test_identical_source_population():
    a, b = manifest(0), manifest(1)
    assert a.keys() == b.keys() and len(a) == 8
    assert [k for k in a if a[k] != b[k]] == ["fabric.sv"]
    with pytest.raises(ValueError):
        sources(True)


@pytest.mark.parametrize("file", ["other.sv", "marker.sv", "SHA256SUMS"])
def test_source_drift(tmp_path, file):
    root = copytree(ROOT, tmp_path/"fixture")
    (root/file).write_text("changed")
    with pytest.raises(ValueError, match="drift"):
        sources(0, root)


def test_hand_sites_and_distinct_parent_types():
    from scripts.parent_oracles import oracle
    off, on = map(oracle, (0, 1))
    assert off["syntax"] == on["syntax"]
    assert off["active"]["marker"] == [] and on["active"]["marker"] == ["selector"]
    assert off["active"]["bypass"] == ["fabric", "selector"]
    assert on["active"]["bypass"] == ["fabric"]
    for row in (off, on):
        assert len(row["sites"]) == 12
        assert list(row["paths"].values()).count("bit_cell") == 6
        assert len(row["active"]["bit_cell"]) == 3
        assert sum(map(len, row["active"].values())) == 9
        assert sum(map(len, row["syntax"].values())) == 10


def test_reject_duplicate_vvp_scopes():
    from scripts.parent_oracles import scopes
    line = 'S_1 .scope module, "fabric" "fabric" 3 1;\n'
    assert scopes(line) == {"fabric": "fabric"}
    with pytest.raises(ValueError):
        scopes(line+line)


def test_lexical_keeps_decoys_and_rejects_substrings():
    from scripts.parent_context import lexical
    files = {"m.sv": b"module m;", "a.sv": b'// m', "b.sv": b'"m"',
             "c.sv": b"mm m_x m$ m0 $m"}
    assert sorted(lexical(files, "m")) == ["a.sv", "b.sv", "m.sv"]
    with pytest.raises(ValueError):
        lexical(files, ".*")


def test_raw_context_has_no_predicted_parents():
    from scripts.parent_context import witnesses

    class Counter:
        def encode(self, text, **kwargs):
            return text.encode()

    answers = witnesses(Counter(), sources(0))
    assert all("parents" not in r["raw"] for r in answers.values())
    assert answers["marker"]["lexical"]["parents"] == ["selector", "status_bank"]
    assert answers["fabric"]["lexical"]["parents"] == []


def test_reject_incomplete_or_unqualified_results():
    from scripts.parent_engines import project
    row = dict(offset=0, total=1, count=1, truncated=False, items=[dict(qualified_name="a.b")])
    assert project("kgraph", row) == ["a"]
    for change in (dict(truncated=True), dict(items=[]), dict(items=[dict(qualified_name="b")])):
        with pytest.raises(ValueError):
            project("kgraph", dict(row, **change))
    with pytest.raises(ValueError):
        project("rtlprep", dict(next_offset=1))


def test_path_variation_never_masks_site_drift():
    from scripts.parent_engines import stable
    original = {"q": dict(snapshot_sha256="one", items=[dict(line=1)])}
    moved = {"q": dict(snapshot_sha256="two", items=[dict(line=1)])}
    assert stable(original) == stable(moved)
    moved["q"]["items"][0]["line"] = 2
    assert stable(original) != stable(moved)


def test_scoring_keeps_empty_sets_additions_and_omissions():
    from scripts.parent_metrics import score, totals
    expected = {"marker": [], "bypass": ["a", "b"], "other": []}
    got = {"marker": ["x"], "bypass": ["b"], "other": []}
    result = score(got, expected)
    assert result["all"] == dict(n=3, exact=1, common=1, missing=1, added=1)
    assert result["stable"]["exact"] == 1 and result["sensitive"]["exact"] == 0
    assert totals({"q": dict(query=3, native=7)}) == dict(query=3, native=7, total=10)
    with pytest.raises(ValueError):
        score(dict(got, marker=["x", "x"]), expected)
    with pytest.raises(ValueError):
        score({}, expected)
