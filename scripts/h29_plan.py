"""Verify the frozen H29 metadata without any HDL, EDA tools or provider."""
from collections import Counter
from pathlib import Path

from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.h28_accounting import slots
from scripts.h28a_ledger import MANIFEST, RATE, sha
from scripts.h29_audit import check_schedule
from scripts.h29_prepare import forecast
from scripts.oracle_evidence_representation import parse_json


HOME = Path(__file__).resolve().parents[1]/"benchmarks/h29"
PIN = "d7a799fd66037e9f19d699bc78cff75f14a78939e294886ca61a8ee2dd820d5f"


def validate(raw: bytes) -> dict:
    require(sha(raw) == PIN, "frozen H29 plan")
    m = parse_json(raw)
    require(encode(m) == raw and m["h28"] == MANIFEST and m["schema"] == "h29_whole_files_v1"
            and m["execution"] == dict(authorized=False, generations=0, spend_nusd=0), "offline plan")
    check_schedule(m["cases"], m["schedule"])
    cases, totals, distinct = m["cases"], {}, set()
    for case in cases.values():
        require(set(case["arms"]) == set("ANI") and case["order"] == "AI", "changed arms")
        for arm, cell in case["arms"].items():
            n = cell["input_tokens"]
            require(0 < n <= RATE.input_cap and cell["sha256"] not in distinct, "message identity")
            distinct.add(cell["sha256"])
            totals.setdefault(case["panel"], Counter())[arm] += n
    inputs = sum(cases[k["case"]]["arms"][k["arm"]]["input_tokens"] for k in slots(m, PIN).values())
    require(len(distinct) == 51 and totals == m["per_pass"] and inputs == m["scheduled_input_tokens"]
            and inputs == 2*sum(c["A"]+c["I"] for c in totals.values()), "token totals")
    return m


if __name__ == "__main__":
    print(forecast(validate((HOME/"plan.json").read_bytes())))
