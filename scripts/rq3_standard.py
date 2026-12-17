"""Public 7O synchronous comparison. Default quote needs neither credentials nor network."""
import argparse
from contextlib import closing
from http.client import HTTPSConnection
import json
import os
from pathlib import Path
from time import perf_counter_ns

from rtlprep.native_ledger import require
from scripts.audit_rq3_api import summarize
from scripts.audit_rq3_dry import compact
from scripts.oracle_evidence_representation import parse_json
from scripts.rq3_api import execute
from scripts.rq3_handoff import packets
from scripts.rq3_manual import SCHEMA, schedule, score
from scripts.rq3_responses import Tariff, decode, natural
from scripts.score_rq3_pilot import references

SOURCE = "https://developers.openai.com/api/docs/pricing/ 2026-12-16 standard short"
RATES = {"gpt-6.2-sol": Tariff(SOURCE, 2000, 100, 10000, 2048, 2048),
         "gpt-6.1-terra": Tariff(SOURCE, 1000, 50, 5000, 2048, 2048)}
COUNT = "/v1/responses/input_tokens"
GENERATE = "/v1/responses"
MAX_BYTES = 2**20


def ordered(conditions: Path) -> list:
    trials = schedule(packets(conditions))
    return sorted(trials, key=lambda row: (0, row[1]) if row[0] == "w4-0-B" else (1, ""))


def quote(model: str) -> dict:
    reserve = RATES[model].reservation
    return dict(model=model, unit="nUSD", pilot=3*reserve, full_including_pilot=48*reserve)


def post(connection, path: str, data: bytes, headers: dict) -> bytes:
    """One HTTP request, without redirects or automatic retries."""
    with closing(connection):
        connection.request("POST", path, data, {"Content-Type": "application/json", **headers})
        response = connection.getresponse()
        if response.status == 429 and hasattr(response, "read"):
            # Never log the body, which may contain account or request data.
            try:
                code = json.loads(response.read(65536))["error"]["code"]
            except (KeyError, TypeError, ValueError):
                code = None
            if code in ("insufficient_quota", "rate_limit_exceeded"):
                raise ValueError(f"HTTP 429 ({code}), reconcile before retry")
        require(response.status == 200, f"HTTP {response.status}, reconcile before retry")
        result = response.read(MAX_BYTES+1)
        require(0 < len(result) <= MAX_BYTES, "invalid response size")
        return result


def openai(path: str, data: bytes) -> bytes:
    require(path in (COUNT, GENERATE), "unexpected endpoint")
    key = os.environ.get("OPENAI_API_KEY")
    require(key and key.isascii() and key.isprintable() and not any(c.isspace() for c in key),
            "missing or invalid API key")
    return post(HTTPSConnection("api.openai.com", timeout=120), path, data,
                {"Authorization": "Bearer " + key})


class Standard:
    def __init__(self, model: str, transport=None, *, simulated: bool):
        self.model = model
        self.tariff = RATES[model]
        self.name = "loopback-7o" if simulated else "openai-standard-7o"
        self.transport = transport
        require(transport is None or simulated == (transport is not openai), "transport mismatch")

    def prepare(self, prompt: str) -> bytes:
        return compact(dict(model=self.model, input=prompt, tools=[], tool_choice="none",
                            truncation="disabled", max_output_tokens=self.tariff.output_cap,
                            store=False, stream=False, background=False, service_tier="default",
                            reasoning={"effort": "medium"}, prompt_cache_options={"mode": "explicit"}))

    def send(self, body: bytes) -> bytes:
        require(self.transport is not None, "offline")
        obj = parse_json(body)
        require(body == self.prepare(obj["input"]), "request mismatch")
        count_body = compact({k: obj[k] for k in ("input", "model", "tools")})
        preflight = self.transport(COUNT, count_body)
        count = parse_json(preflight)
        require(count["object"] == "response.input_tokens" and
                0 < natural(count["input_tokens"], "preflight") <= self.tariff.input_cap,
                "preflight bound")
        start = perf_counter_ns()
        raw = self.transport(GENERATE, body)
        elapsed = perf_counter_ns()-start
        return compact(dict(count=preflight.decode(), response=raw.decode(), generation_ns=elapsed))

    def parse(self, raw: bytes) -> dict:
        receipt = parse_json(raw)
        result = parse_json(receipt["response"])
        require(result["service_tier"] == "default" and result["object"] == "response",
                "unverified service tier or object")
        item = decode(receipt["response"].encode(), self.model, self.tariff)
        before = parse_json(receipt["count"])
        require(before["object"] == "response.input_tokens" and
                natural(before["input_tokens"], "count") == item["input_tokens"], "token drift")
        writes = result["usage"]["input_tokens_details"].get("cache_write_tokens")
        require(item["cached_tokens"] == 0 and
                (writes is None or natural(writes, "cache writes") == 0), "unexpected cache activity")
        return dict(item, cache_write_tokens=writes,
                    generation_ns=natural(receipt["generation_ns"], "generation time"))


def audit(trials: list, oracle: Path, folder: Path, model: str, simulated: bool) -> dict:
    provider = Standard(model, simulated=simulated)
    result = execute(folder, trials, provider, quote(model)["full_including_pilot"], "audit")
    records = result["records"]
    journal = dict(schema=SCHEMA, model=model, entries=[
        dict(id=r["message"], status=r["status"], raw=r["raw"]) for r in records])
    grades = score(trials, references(oracle), journal)
    for arm, group in grades["conditions"].items():
        selected = [r for r in records if r["arm"] == arm]
        resources = summarize(selected)
        resources["generation_ns"] = sum(r["generation_ns"] for r in selected)
        resources["cache_write_unknown"] = sum(r["cache_write_tokens"] is None for r in selected)
        group["resources"] = resources
    return dict(simulated=simulated, model=model, state=result["state"],
                received=len(records), estimated_nusd=result["spent_nusd"],
                conditions=grades["conditions"], rows=grades["rows"])


def live(trials: list, model: str, folder: Path, phase: str, authorization: int):
    limits = quote(model)
    require(phase in ("pilot", "continue"), "unknown phase")
    pilot = phase == "pilot"
    require(authorization == limits["pilot" if pilot else "full_including_pilot"],
            "explicit amount required for this model and phase")
    require(bool(os.environ.get("OPENAI_API_KEY")), "missing API key")
    provider = Standard(model, openai, simulated=False)
    ceiling = limits["full_including_pilot"]
    if not pilot:
        prior = execute(folder, trials, provider, ceiling, "audit")
        require(prior["received"] >= 3, "pilot incomplete")
    result = execute(folder, trials, provider, ceiling, "start" if pilot else "resume",
                     limit=3 if pilot else None)
    return dict(model=model, received=result["received"], estimated_nusd=result["spent_nusd"],
                state=result["state"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("quote", "pilot", "continue", "audit", "audit-mock"))
    parser.add_argument("model", choices=RATES)
    parser.add_argument("--conditions", type=Path)
    parser.add_argument("--campaign", type=Path)
    parser.add_argument("--oracle", type=Path)
    parser.add_argument("--authorize-nusd", type=int)
    args = parser.parse_args()
    if args.mode == "quote":
        report = quote(args.model)
    else:
        require(args.conditions and args.campaign, "conditions and campaign required")
        trials = ordered(args.conditions)
        if args.mode.startswith("audit"):
            require(args.oracle, "oracle required for scoring")
            report = audit(trials, args.oracle, args.campaign, args.model, args.mode == "audit-mock")
        else:
            report = live(trials, args.model, args.campaign, args.mode, args.authorize_nusd)
    print(json.dumps(report, sort_keys=True, indent=2))
