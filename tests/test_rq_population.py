import shutil

import pytest

from rtlprep.rq_population import partition, reconcile
from scripts.check_slice_writers import FIX, measure

pytestmark = pytest.mark.skipif(not shutil.which("slang"), reason="slang unavailable")


def test_substitution_at_equal_count(tmp_path):
    _, report, _, _ = measure(FIX / "guard_pairs.sv", tmp_path / "run")
    result = partition(report)
    result["items"]["missing"] = result["items"].popitem()[1]
    with pytest.raises(ValueError, match="membership"):
        reconcile(report, result)


def test_operand_order_matters():
    from rtlprep.rq_expressions import compare_tree
    def lit(x):
        return dict(kind="IntegerLiteral", value=str(x))

    def projected(x):
        return dict(kind="literal", literal_kind="IntegerLiteral", value=str(x))

    src = dict(kind="BinaryOp", op="Subtract", left=lit(2), right=lit(1))
    dst = dict(kind="binary", operator="Subtract", left=projected(2), right=projected(1))
    assert compare_tree(src, dst, None, lambda *_: None) == "match"
    dst["left"], dst["right"] = dst["right"], dst["left"]
    assert compare_tree(src, dst, None, lambda *_: None) == "mismatch"
