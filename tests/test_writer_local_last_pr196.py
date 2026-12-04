import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.writer_local_last import eligible, ordered_paths
from scripts.oracle_writer_decode_guards_pr192 import PROBES as OBS192
from scripts.oracle_writer_decode_initial_pr193 import PROBES as OBS193
from scripts.oracle_writer_last_decode_pr196 import verify_rtl_correspondence


def test_order_uses_evidence_without_sorting_by_source_spelling():
    assert ordered_paths(["/z", "/a", "/p"], {("/a", "/z"): "/z", ("/p", "/z"): "/z",
                                             ("/a", "/p"): "/p"}) == ["/z", "/p", "/a"]


def test_missing_or_cyclic_order_stays_unavailable():
    with pytest.raises(Unsupported, match="missing_conditional_order"):
        ordered_paths(["/a", "/b"], {})
    with pytest.raises(Unsupported, match="inconsistent_order"):
        ordered_paths(["/a", "/b", "/c"], {("/a", "/b"): "/a", ("/b", "/c"): "/b", ("/a", "/c"): "/c"})


def test_overlapping_labels_are_refused_only_when_the_case_is_evaluated():
    leaf = {"inputs": [{"signal": "b"}], "output_by_input_mask": "01"}
    choices = [{"condition": "/guard", "value": 0}, {"case": "/case", "item": 0}]
    assert eligible(choices, {"b": 1}, {"/guard": leaf}, {"/case": [leaf, leaf]}) is False
    choices[0]["value"] = 1
    with pytest.raises(Unsupported, match="multiple_true_case_labels"):
        eligible(choices, {"b": 1}, {"/guard": leaf}, {"/case": [leaf, leaf]})


def test_real_value_comparison_also_checks_reported_stimuli():
    rows = {192: list(OBS192), 193: list(OBS193)}
    assert len(verify_rtl_correspondence(rows)) == 19
    wrong = list(rows[192][5])
    wrong[5] = 0
    rows[192][5] = wrong
    with pytest.raises(AssertionError):
        verify_rtl_correspondence(rows)
