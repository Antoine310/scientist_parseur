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
