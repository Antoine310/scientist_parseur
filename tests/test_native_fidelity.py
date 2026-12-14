from hashlib import sha256
import pytest

from rtlprep.completeness_reference import digest
from rtlprep.native_fidelity import footprint


def test_overlapping_physical_spans(tmp_path):
    pytest.importorskip("pyslang")
    from rtlprep.raw_anchors import lex
    raw = b"x = a + b;\n"
    (tmp_path / "source.sv").write_bytes(raw)
    ref = dict(files=["source.sv"], configuration={"files": {"source.sv": sha256(raw).hexdigest()}})
    anchors = {"files": [{"tokens_sha256": digest(list(lex(raw)[0].items()))}]}
    row = dict(span=[[0, 1, 1], [0, 1, 9]], tokens=5, tokens_sha256=digest(["x", "=", "a", "+", "b"]))
    op = dict(location=[0, 1, 7], token="+")
    args = (tmp_path, ref, anchors, {0: [row, row, op]}, {0: {(1, 7), (1, 10)}})
    files, totals = footprint(*args)
    assert totals == dict(tokens=6, covered=5, also_anchored=1)
    assert files[0]["indices_sha256"] == digest(list(range(5)))
    op["token"] = "-"
    with pytest.raises(ValueError, match="operator integrity"):
        footprint(*args)
    row["tokens_sha256"] = digest(["x", "=", "b", "+", "a"])
    with pytest.raises(ValueError, match="span integrity"):
        footprint(*args)
