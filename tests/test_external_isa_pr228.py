from hashlib import sha256

import pytest

from scripts import oracle_external_isa_pr228 as oracle


@pytest.mark.parametrize("corrupt", (False, True))
def test_exact_image_groups_preserve_the_link_to_each_rtl_report(monkeypatch, corrupt):
    monkeypatch.setattr(oracle, "CAMPAIGNS", (218, 219))
    image = b"0000006f\n"
    digest = sha256(image).hexdigest()
    case = {"program": "loop.hex", "program_sha256": digest, "id_samples": [[3, 0x100, 0x6F, 0]],
            "store_signature": []}
    base = {"status": "passed", "retirement_trace": "not_observed"}
    reports = {218: {**base, "cases": {"loop-direct": case}}, 219: {**base, "cases": {"loop-direct": case}}}
    if corrupt:
        with pytest.raises(AssertionError):
            oracle.images(reports, lambda n, _: image if n == 218 else image + b"\n")
    else:
        group, = oracle.images(reports, lambda *_: image).values()
        result = oracle.verify("REF_STEP 00000100 0000006f 00000100 0\n", group)
        assert result["rtl_references"] == [[218, "loop-direct"], [219, "loop-direct"]]
        assert result["rtl_bus_profiles"] == 2 and result["rtl_id_profiles"] == 1
