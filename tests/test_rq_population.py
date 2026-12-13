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
