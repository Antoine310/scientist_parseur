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
