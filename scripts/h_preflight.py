"""Private campaign ledger rehearsal. Synthetic transport only, no credentials."""
from dataclasses import replace
import json
from pathlib import Path
import sys
import tempfile

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from scripts.audit_rq3_dry import compact
from scripts.h_cost import MARGIN, count
from scripts.h_matrix import trials
from scripts.h_receipt import audit
from scripts.h_rehearsal import DISTINCT, order
from scripts.oracle_evidence_representation import parse_json
from scripts.rq3_api import execute
from scripts.rq3_standard import COUNT, GENERATE, Standard
from scripts.run_rq3_dry import digest

BUDGET = {"gpt-6.1-terra": 1760000000, "gpt-6.2-sol": 3100000000}
INPUT, OUTPUT = 1408, 512


def schedule(roots):
    cases = []
    for group, root in enumerate(roots):
        rows = {(r["index"], r["mode"]): r for r in trials(root)}
        require(len(rows) == 224, "population")
        for i in range(32):
            require(rows[i, "R1"]["raw"] == rows[i, "R0"]["raw"], "alias drift")
            for arm in order(32*group+i):
                row = rows[i, arm]
                require(not row["error"] and row["missing"] == 0, "missing or incomplete")
                raw = row["raw"]
                cases.append((f"{group}-{i}", arm, dict(text=raw.decode(), id=digest(raw))))
    require(len(cases) == 64*len(DISTINCT), "trial count")
    return cases


class Synthetic:
    def __init__(self, measure):
        self.measure = measure
        self.counts = self.generations = 0

    def __call__(self, endpoint, body):
        req = parse_json(body)
        n = self.measure(req["input"].encode())
        if endpoint == COUNT:
            self.counts += 1
            return compact(dict(object="response.input_tokens", input_tokens=n))
        require(endpoint == GENERATE and req["max_output_tokens"] == OUTPUT
                and req["store"] is False and req["tools"] == []
                and req["truncation"] == "disabled", "request profile")
        self.generations += 1
        # Simulate maximum billable usage and incomplete answers, never a model score.
        return compact(dict(object="response", id="dry_"+digest(body), model=req["model"],
                            status="incomplete", incomplete_details={"reason": "max_output_tokens"},
                            output=[], service_tier="default",
                            usage=dict(input_tokens=n, output_tokens=OUTPUT, total_tokens=n+OUTPUT,
                                       input_tokens_details=dict(cached_tokens=0, cache_write_tokens=0),
                                       output_tokens_details=dict(reasoning_tokens=OUTPUT))))


def service(model, transport):
    adapter = Standard(model, transport, simulated=True)
    adapter.tariff = replace(adapter.tariff, input_cap=INPUT, output_cap=OUTPUT)
    return adapter


def rehearse(folder, cases, model, measure):
    mock = Synthetic(measure)
    api = service(model, mock)
    budget = BUDGET[model]
    require(api.tariff.reservation*len(cases) <= budget, "campaign bound")
    first = execute(folder, cases, api, budget, "start", limit=1)
    require(first["received"] == 1, "first receipt")
    run = execute(folder, cases, api, budget, "resume")
    review = execute(folder, cases, api, budget, "audit")
    require(run == review and run["state"] == "complete" and
            mock.counts == mock.generations == len(cases), "ledger mismatch")
    require(all(x["status"] == "budget_exceeded" for x in review["records"]), "status drift")
    return dict(synthetic=True, trials=mock.generations, estimated_nusd=run["spent_nusd"],
                reserved_max_nusd=api.tariff.reservation*len(cases))


def run(cases, measure):
    with tempfile.TemporaryDirectory() as work:
        return {model: rehearse(Path(work)/model, cases, model, measure) for model in BUDGET}


if __name__ == "__main__":
    if sys.argv[1:] and sys.argv[1] == "--private":
        legacy, extension, ranks = map(Path, sys.argv[2:])
        audit(legacy, extension)
        enc = tokenizer(ranks)
        result = run(schedule((legacy, extension)), lambda b: count(enc, b)+MARGIN)
    else:
        fixtures = [(str(i), "toy", dict(text=str(i), id=digest(str(i).encode()))) for i in range(3)]
        result = run(fixtures, lambda b: INPUT)
    print(json.dumps(result, sort_keys=True))
