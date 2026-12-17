"""One-shot execution of the 7S public messages, with separate phase ceilings."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
from time import monotonic, perf_counter_ns, sleep
from zipfile import ZipFile

from rtlprep.native_ledger import require
from scripts.rq3_halt import anchors, packet, question, select, sources
from scripts.rq3_standard import COUNT, GENERATE, Standard, openai, RATES
from scripts.score_rq3_halt import grade

CAP = {"VR": 550000000, "F": 3320000000}
INPUT = {"VR": 4096, "F": 110000}
ROOT = Path("measurements")
MODELS = ("gpt-6.2-sol", "gpt-6.1-terra")
ARCHIVES = (
    (17106897075, "255350decf3c39e71e3362d127243b78d263341931f5b8942e4c8d51ddc5b388", "cva6-rv64.json"),
    (17107353273, "d45d0563e942d8aac87d3015130bbda7775b3d94862a428b09a4cb91849447e0", "rq3-cross-module.json"),
    (17107841760, "eb17ac33d9e4a6db5bea337fec40b13173e544614a4d19f44e8c74a586f57931", "cost.json"),
)


def messages():
    data = []
    for number, pin, member in ARCHIVES:
        path = Path(f"{number}.zip")
        require(sha256(path.read_bytes()).hexdigest() == pin, "archive mismatch")
        with ZipFile(path) as z:
            data.append(json.loads(z.read(member)))
    delivery, links, reference = data
    files = sources(Path("upstream"), delivery)
    sites = anchors(links, delivery)
    result = {}
    for item in reference["rows"]:
        key, arm = item["case"], item["arm"]
        level = int(key[0])
        text = packet(files, select(level, sites), question(level, key[1] == "b"), arm)
        require(sha256(text.encode()).hexdigest() == item["sha256"], "message drift")
        result[key, arm] = text
    require(len(result) == 36, "population")
    return result


def history(runs, phase, current, sha):
    require(phase in CAP, "phase")
    active = [r for r in runs if r["display_title"] != "RQ3-7T-check"]
    expected = ["VR"] if phase == "VR" else ["VR", "F"]
    require(len(active) == len(expected), "duplicate or missing dispatch")
    for run, label in zip(sorted(active, key=lambda x: x["id"]), expected, strict=True):
        require(run["display_title"] == "RQ3-7T-"+label and run["head_sha"] == sha
                and run["run_attempt"] == 1 and run["event"] == "workflow_dispatch"
                and run["head_branch"] == "main" and run["actor"]["login"] == "Antoine310",
                "dispatch mismatch")
        if label == phase:
            require(run["id"] == current, "current run")
        else:
            require(run["conclusion"] == "success", "previous phase")


def schedule(phase):
    require(phase in CAP, "unknown phase")
    for i, key in enumerate(f"{level}{v}" for level in range(1, 7) for v in "ab"):
        for j, model in enumerate(MODELS):
            for arm in (phase if (i+j) % 2 == 0 else phase[::-1]):
                yield key, model, arm


def save(name, value):
    with (ROOT / (name+".json")).open("x") as f:
        json.dump(value, f, sort_keys=True)


class Reserved:
    def __init__(self, transport, rate, available, tag, info):
        self.transport, self.rate, self.available = transport, rate, available
        self.tag, self.info, self.bound = tag, info, None
        self.pending = False

    def send(self, path, body):
        if path == COUNT:
            require(self.bound is None, "duplicate count")
            raw = self.transport(path, body)
            n = json.loads(raw)["input_tokens"]
            require(type(n) is int and 0 < n <= self.rate.input_cap, "input ceiling")
            self.bound = n*self.rate.input_rate + self.rate.output_cap*self.rate.output_rate
            save(self.tag+"-count", dict(self.info, input_tokens=n, maximum_nusd=self.bound))
            return raw
        require(path == GENERATE and self.bound is not None and not self.pending
                and self.bound <= self.available, "reservation refused")
        self.pending = True
        save(self.tag+"-start", self.info)
        return self.transport(path, body)


def collect(block, phase, transport, *, simulated):
    require(simulated == (transport is not openai), "transport")
    require(sum(CAP.values()) + 223382000 == 4093382000, "phase ceilings")
    require([(RATES[m].input_rate, RATES[m].output_rate, RATES[m].output_cap)
             for m in MODELS] == [(2000, 10000, 2048), (1000, 5000, 2048)], "price drift")
    ROOT.mkdir()
    save("manifest", dict(phase=phase, simulated=simulated, ceiling_nusd=CAP[phase],
                          sha=os.environ["GITHUB_SHA"], run=os.environ["GITHUB_RUN_ID"]))
    spent, ids, last = 0, set(), {}
    for pos, (key, model, arm) in enumerate(schedule(phase)):
        if not simulated and phase == "F" and model in last:
            sleep(max(0, 65-(monotonic()-last[model])))
        text = block[key, arm]
        tag = f"trial-{pos:02d}"
        info = dict(case=key, model=model, arm=arm, message=sha256(text.encode()).hexdigest())
        tariff = replace(RATES[model], input_cap=INPUT[phase])
        reserved = Reserved(transport, tariff, CAP[phase]-spent, tag, info)
        provider = Standard(model, transport, simulated=simulated)
        provider.tariff = tariff
        provider.transport = reserved.send
        start = perf_counter_ns()
        raw = provider.send(provider.prepare(text))
        last[model] = monotonic()
        elapsed = perf_counter_ns()-start
        result = provider.parse(raw)
        rid = result.pop("response_id")
        require(rid not in ids and result["cost_nusd"] <= reserved.bound, "receipt drift")
        ids.add(rid)
        spent += result["cost_nusd"]
        save(tag, dict(info, **result, elapsed_ns=elapsed, receipt_sha256=sha256(raw).hexdigest(),
                       total_tokens=result["input_tokens"]+result["output_tokens"]))
    save("complete", dict(received=len(ids), estimated_nusd=spent))


def score(block, phase):
    results = []
    for pos, (key, model, arm) in enumerate(schedule(phase)):
        rec = json.loads((ROOT / f"trial-{pos:02d}.json").read_bytes())
        text = block[key, arm]
        require((rec["case"], rec["model"], rec["arm"]) == (key, model, arm)
                and rec["message"] == sha256(text.encode()).hexdigest(), "trial drift")
        result = (grade(key, text, rec["raw"]) if rec["status"] == "response"
                  else {"status": rec["status"]})
        results.append(dict(case=key, model=model, arm=arm, **result))
    save("scores", results)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step", choices=("verify", "collect", "score"))
    step = cli.parse_args().step
    block = messages()
    phase = os.environ["MODE"]
    if phase != "check":
        history([json.loads(s) for s in Path("history.jsonl").read_text().splitlines()],
                phase, int(os.environ["GITHUB_RUN_ID"]), os.environ["GITHUB_SHA"])
    if step == "collect":
        require(phase in CAP and os.environ.get("OPENAI_API_KEY"), "authorization")
        collect(block, phase, openai, simulated=False)
    if step == "score":
        score(block, phase)
