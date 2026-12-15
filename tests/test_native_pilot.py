import pytest
from scripts.rtlprep_pilot import generate, transition, design


def test_independent_examples(tmp_path):
    for clear_last in (True, False):
        public, answers = generate(tmp_path/str(clear_last), 4, clear_last)
        assert [a["value"] for a in answers] == [0, 0 if clear_last else 3, 5, None]
        assert all(set(q) == {"id", "question"} for q in public["questions"])
        assert transition(4, clear_last, 0, 2, 0) != transition(4, clear_last, 5, 2, 0)
        assert transition(4, clear_last, 5, 2, 15) == 0
    with pytest.raises(ValueError):
        design(32, True)
