"""Reconstruct the 16 public H18 messages and audit local receipts. No live transport."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import sys

from rtlprep.hybrid_source import NOTICE
from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.raw_anchors import source_bytes
from scripts.h13_messages import BASE, FILES, INTRO, views
from scripts.h13_score import allowed, citations, parse, rubric, visible
from scripts.h15_compare import GUIDE, KEY, restore
from scripts.h16_audit import anchors
from scripts.lot3_audit import decode
from scripts.lot3_hybrid import build, inputs
from scripts.lot4_temporal import G
from scripts.oracle_evidence_representation import parse_json
from scripts.rq3_api import execute
from scripts.rq3_standard import Standard

HOME = BASE.parent/"h18"
ARMS = "ABGH"
SPEC = "8de6aed1fdb20b2bc3eb326460877c852dd4f01a2aea3b7e793b971adb635dc6"
H_SHA = "692afa233e5bddf46a79e1103cf20f8a6f847bd96223db3fc505d4929ac4c626"


# Direct line intersections computed from the four frozen deliveries before scoring.
# Verified against the bodies again during the private receipt replay.
MISSING = {"A": set(), "B": set(), "G": {"O:536", "O:541", "S:254", "S:255", "S:256"}}
MISSING["H"] = MISSING["G"]


def fingerprint(data: bytes) -> str:
    return sha256(data).hexdigest()


def protocol() -> tuple[dict, dict]:
    config = (HOME/"protocol.json").read_bytes()
    require(fingerprint(config) == SPEC, "protocol drift")
    spec = parse_json(config)
    prior = (HOME/"preflight.json").read_bytes()
    require(fingerprint(prior) == spec["preflight_sha256"], "message plan drift")
    plan = parse_json(prior)
    require(fingerprint((BASE/"rubric.json").read_bytes()) == spec["rubric_h13_sha256"],
            "historical rubric drift")
    historic = parse_json((BASE/"questions.json").read_bytes())
    require(plan["cases"][:2] == [historic[i][1] for i in spec["historical_indices_zero_based"]],
            "historical questions")
    counts = spec["provider_counts"]
    require(len(plan["items"]) == len(counts) == spec["generation_cap"] == 16 and
            len({r["sha"] for r in plan["items"]}) == 16, "population")
    require(all(type(n) is int and 0 < n <= spec["input_cap"] for n in counts)
            and sum(counts)*spec["input_nusd"] + len(counts)*spec["output_cap"]*spec["output_nusd"]
            == spec["reservation_nusd"] <= spec["budget_nusd"] == 600_000_000, "reservation")
    return spec, plan


def targets(spec: dict) -> list:
    old = rubric()
    return [old[i] for i in spec["historical_indices_zero_based"]] + [
        [allowed(span) for _, span in case] for case in spec["new_cases"]]


def contexts(reports: Path, root: Path, temporal: Path) -> tuple[dict, dict]:
    """Derive coverage from sites present in each text, not enclosing intervals."""
    profile = "cva6-rv64"
    native = inputs(reports, profile)["nba-decisions"]
    files = {f: source_bytes(root, f, native["checksums"][f]).decode().splitlines()
             for f in FILES.values()}
    generated = views(files, native)
    bodies, coverage = {}, {}
    for arm, keep, text in (next(generated), next(generated)):
        bodies[arm] = text
        coverage[arm] = visible(files, arm, keep)
    hybrid = build(reports, root, profile)
    enriched = temporal.read_bytes()
    require(fingerprint(hybrid.encode()) == G[profile] and fingerprint(enriched) == H_SHA
            and enriched.startswith((hybrid+"\n").encode()), "lot 3 or 4 drift")
    bodies.update(G=hybrid, H=enriched.decode())
    base, patch = hybrid.split("\n"+NOTICE+"\n")
    prefix = KEY+"\n"+GUIDE+"\n"
    require(base.startswith(prefix), "legend")
    direct = anchors(restore(base[len(prefix):]))
    _, _, added, _ = decode(patch, {k: files[f] for k, f in FILES.items()})
    coverage["H"] = coverage["G"] = direct | {f"{code}:{n}" for code, n in added}
    return bodies, coverage


def messages(plan: dict, bodies: dict, enc):
    for j, row in enumerate(plan["items"]):
        i, arm = j//4, ARMS[(j//4+j) % 4]
        text = f'{INTRO}\n{plan["cases"][i]}\n{bodies[arm]}'
        require((i, arm, fingerprint(text.encode()), len(enc.encode_ordinary(text))) ==
                (row["case"], row["view"], row["sha"], row["n"]), "prompt drift")
        yield i, arm, text


def receipts(folder: Path, prompts, spec: dict, plan: dict):
    """Only 'audit' mode can open a ledger. Credential-free and never sends requests."""
    ids = set()
    for j, (i, arm, msg) in enumerate(prompts):
        n = spec["provider_counts"][j]
        api = Standard(spec["model"], simulated=False)
        api.name = "h18-standard"
        api.tariff = replace(api.tariff, input_cap=n, output_cap=spec["output_cap"])
        trial = [(str(i), arm, dict(id=plan["items"][j]["sha"], text=msg))]
        result = execute(folder/f"db{i}{arm}", trial, api, api.tariff.reservation, "audit")
        r, = result["records"]
        require(r["response_id"] not in ids and r["input_tokens"] == n, "count or id")
        ids.add(r["response_id"])
        answer = parse(r["raw"].encode()) if r["status"] == "response" else None
        yield dict(i=i, arm=arm, answer=answer, raw_sha256=fingerprint(r["raw"].encode()),
                   **{k: r[k] for k in ("input_tokens", "output_tokens", "cached_tokens",
                                        "reasoning_tokens", "cost_nusd", "generation_ns", "status")})
    require(len(ids) == spec["generation_cap"], "incomplete panel")


def replay(reports: Path, root: Path, temporal: Path, ranks: Path, folder: Path) -> list:
    spec, plan = protocol()
    keys = targets(spec)
    bodies, coverage = contexts(reports, root, temporal)
    lines = set().union(*(span for case in keys for span in case))
    for arm in ARMS:
        require(lines - coverage[arm] == MISSING[arm], "public coverage drift")
    prompts = messages(plan, bodies, tokenizer(ranks))
    return [dict(row, evidence=citations(row["answer"], keys[row["i"]], coverage[row["arm"]]))
            for row in receipts(folder, prompts, spec, plan)]


if __name__ == "__main__":
    rows = replay(*map(Path, sys.argv[1:]))
    published = parse_json((HOME/"results.json").read_bytes())
    require(rows == [{k: v for k, v in r.items() if k != "grade"} for r in published], "receipt mismatch")
    print("All 16 receipts, observed counts, responses and direct citation checks match.")
