from hashlib import sha256

import pytest

from rtlprep.rq_core_fields import anchor, source_lines
from rtlprep.rq_expressions import compare_tree


def test_line_anchor_requires_exact_source_and_positive_index(tmp_path):
    p = tmp_path / "test.sv"
    p.write_bytes(b"first\nsecond\n")
    files = {p.name: sha256(p.read_bytes()).hexdigest()}
    lines = source_lines(tmp_path, files)
    assert anchor(lines, dict(file=p.name, line=2)) == sha256(b"second").hexdigest()
    for n in (0, True, 3):
        assert anchor(lines, dict(file=p.name, line=n)) is None
    p.write_bytes(b"changed")
    with pytest.raises(ValueError, match="digest"):
        source_lines(tmp_path, files)
    with pytest.raises(ValueError, match="foreign"):
        source_lines(tmp_path, {"../foreign": ""})


def test_ordered_operands_and_operator_are_not_interchangeable():
    def leaf(n):
        return dict(kind="IntegerLiteral", value=str(n))
    def shown(n):
        return dict(kind="literal", literal_kind="IntegerLiteral", value=str(n))
    src = dict(kind="BinaryOp", op="Subtract", left=leaf(1), right=leaf(2))
    dst = dict(kind="binary", operator="Subtract", left=shown(1), right=shown(2))
    def check():
        return compare_tree(src, dst, lambda _: None, lambda *_: None)
    assert check() == "match"
    dst["operator"] = "Add"
    assert check() == "mismatch"
    dst.update(operator="Subtract", left=shown(2), right=shown(1))
    assert check() == "mismatch"
