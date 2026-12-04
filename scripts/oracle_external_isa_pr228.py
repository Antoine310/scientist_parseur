"""Group exact firmware bytes and compare independent ISA semantics to CPU reports."""
from hashlib import sha256

from scripts.oracle_external_isa_pr214 import reconcile

CAMPAIGNS = (218, 219, 221, 222, 224, 225, 226, 227)
SCOPE = "external_rv32_reference_for_pipeline_and_branch_images"


def images(reports, read_image):
    groups = {}
    assert reports.keys() == set(CAMPAIGNS)
    for number in CAMPAIGNS:
        report = reports[number]
        assert report["status"] == "passed" and report["retirement_trace"] == "not_observed"
        for name, case in sorted(report["cases"].items()):
            raw = read_image(number, case["program"])
            digest = sha256(raw).hexdigest()
            assert case["program_sha256"] == digest
            group = groups.setdefault(digest, {"image": raw, "references": [], "bus": [], "id": []})
            assert group["image"] == raw
            group["references"].append([number, name])
            group["bus"].append(case)
            if number != 218:
                rows = case["id_samples"] if number == 219 else case["operand_samples"]
                group["id"].append({"admitted": [row[:3] for row in rows]})
    return groups


def verify(log, group):
    words = [int(line, 16) for line in group["image"].splitlines()]
    return {"rtl_references": group["references"], **reconcile(log, words, group["bus"], group["id"])}
