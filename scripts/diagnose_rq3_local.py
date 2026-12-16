"""7H descriptive diagnostics on audited 7G trials, without changing grades."""
import argparse
from collections import Counter
import json
from pathlib import Path

from rtlprep.native_ledger import require
from scripts.audit_rq3_local import collect, score
from scripts.oracle_evidence_representation import parse_json
from scripts.score_rq3_pilot import references


def locations(citations: list[int], evidence: list[int], size: int) -> dict:
    cited, needed = set(citations), set(evidence)
    require(bool(needed) and all(1 <= i <= size for i in needed), "bad evidence")
    require(len(cited) == len(citations), "duplicate citation")
    outside = {i for i in cited if not 1 <= i <= size}
    # A finite nonempty set has only one possible translation onto another.
    shift = min(needed) - min(cited) if cited else None
    if not cited or {i + shift for i in cited} != needed:
        shift = None
    return dict(hits=len(cited & needed), missing=len(needed - cited),
                extra_inside=len(cited - needed - outside), outside=len(outside),
                exact_translation=shift)


def detail(row: dict, ref: dict, raw: str) -> dict:
    if row["status"] == "budget_exceeded":
        return {"outcome": "truncated"}
    require(row["status"] == "scored", "unexpected 7G status")
    obj = parse_json(raw.encode())
    loc = locations(obj["citations"], ref["evidence"], ref["lines"])
    require(loc["missing"] == len(row["missing_lines"]) and
            loc["outside"] == len(row["nonexistent_lines"]) and
            loc["extra_inside"] + loc["outside"] == len(row["extra_lines"]) and
            (loc["exact_translation"] == 0) == row["citations_exact"], "grade mismatch")
    unknown = obj["cause"] == "unknown_history"
    abstained = obj["value"] is None
    if ref["value"] is None:
        outcome = "abstained" if abstained else "asserted_unknown" if unknown else "missed_unknown"
    else:
        outcome = "unneeded_abstention" if abstained else "numeric"
    return dict(outcome=outcome, citations=obj["citations"], locations=loc,
                inconsistent=unknown != abstained,
                value_and_reason=row["answer_exact"] and row["justification_exact"])


def compare(block: dict) -> dict:
    require(set(block) == set("ABC"), "incomplete triplet")
    return {f"{b}-{a}": block[b]["input_tokens"] - block[a]["input_tokens"]
            for a, b in ("AB", "BC", "AC")}


def diagnose(run: Path, conditions: Path, oracle: Path) -> dict:
    data = collect(run, conditions)
    grades = score(data, oracle)
    refs = references(oracle)
    records = {trial["key"]: trial["measurement"]["response"] for trial in data["pilot"]}
    blocks = {}
    counts = {arm: Counter() for arm in "ABC"}
    for row in grades["rows"]:
        v, q, arm = row["variant"], row["question"], row["condition"]
        response = records.pop(f"{v}-{q}-{arm}")
        info = detail(row, refs[v, q], response["choices"][0]["message"]["content"])
        info["input_tokens"] = response["usage"]["prompt_tokens"]
        blocks.setdefault(f"{v}-{q}", {})[arm] = info
        total = counts[arm]
        total[info["outcome"]] += 1
        total["input_tokens"] += info["input_tokens"]
        if "locations" in info:
            loc = info["locations"]
            total.update({k: loc[k] for k in ("hits", "missing", "extra_inside", "outside")})
            total["translatable"] += loc["exact_translation"] is not None
            total["inconsistent"] += info["inconsistent"]
            total["value_and_reason"] += info["value_and_reason"]
    require(not records and len(blocks) == 16, "unpaired records")
    return dict(schema="rq3_local_diagnostics_v1", totals=counts, blocks=blocks,
                input_deltas={k: compare(block) for k, block in blocks.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("run", "conditions", "oracle"):
        parser.add_argument(name, type=Path)
    print(json.dumps(diagnose(**vars(parser.parse_args())), indent=2, sort_keys=True))
