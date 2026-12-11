"""Descriptive paired scoring for finite RTL agent campaigns."""
from collections import Counter
from itertools import permutations
import re

CONDITIONS = ("raw", "indexed", "mcp")
STRATA = ("shared_rtl", "archived_result", "unanswerable")
ANSWER_TYPES = {"integer": int, "boolean": bool}
METRICS = (
    "exact", "supported_exact", "abstained", "wrong_abstention", "unsupported_answer",
    "invalid_type", "incomplete",
)


def require(condition, reason):
    if not condition:
        raise ValueError(f"Agent campaign: {reason}")


def schedule(repetitions):
    """Cycle through all six orders with a new seed label for each repetition."""
    require(type(repetitions) is int and 1 <= repetitions <= 60, "invalid repeat count")
    orders = tuple(permutations(CONDITIONS))
    return [{"repeat": i, "conditions": list(orders[i % len(orders)])} for i in range(repetitions)]


def score_case(case, row, mode):
    expected = case["expected"]
    valid_type = row["answer"] is None or type(row["answer"]) is ANSWER_TYPES[case["kind"]]
    require(row["status"] in {"completed", "truncated", "error"}, "invalid execution status")
    require(isinstance(row["citations"], list) and all(isinstance(s, str) for s in row["citations"]),
            "invalid citations")
    completed = row["status"] == "completed"
    valid = completed and valid_type
    answer = row["answer"]
    exact = valid and type(answer) is type(expected) and answer == expected
    allowed = set(case["citations"][mode])
    cites = row["citations"]
    return {
        "exact": exact,
        "supported_exact": exact and answer is not None and bool(cites) and set(cites) <= allowed,
        "abstained": valid and answer is None,
        "wrong_abstention": valid and answer is None and expected is not None,
        "unsupported_answer": valid and answer is not None and expected is None,
        "invalid_type": completed and not valid_type,
        "incomplete": not completed,
    }


def valid_digest(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def aggregate(spec, rows):
    """Require the full paired panel and preserve denominators for failed calls."""
    cases = {case["id"]: case for case in spec["cases"]}
    require(len(cases) == len(spec["cases"]) > 0, "missing or repeated case ID")
    for case in cases.values():
        require(case["kind"] in ANSWER_TYPES and case["stratum"] in STRATA, "unknown question kind or stratum")
        expected = case["expected"]
        require((expected is None) == (case["stratum"] == "unanswerable")
                and (expected is None or type(expected) is ANSWER_TYPES[case["kind"]]), "invalid oracle")
        require(case["citations"].keys() == set(CONDITIONS), "citation sets must cover every condition")
    plan = schedule(spec["repetitions"])
    by_key = {}
    identities = set()
    for row in rows:
        mode = row["condition"]
        key = (row["case"], row["repeat"], mode)
        require(key not in by_key, "duplicate paired row")
        require(row["case"] in cases and type(row["repeat"]) is int and 0 <= row["repeat"] < len(plan)
                and mode in CONDITIONS, "unknown paired row")
        require(isinstance(row["model"], str) and row["model"]
                and valid_digest(row["config_sha256"]) and valid_digest(row["packet_sha256"]), "missing identity")
        identities.add((row["model"], row["config_sha256"]))
        for kind in ("input", "output"):
            tokens = row[f"{kind}_tokens"]
            require(type(tokens) is int and 0 <= tokens <= spec[f"{kind}_token_cap"], "token cap exceeded")
            require(row["status"] != "completed" or tokens > 0, "missing tokens for completed response")
        by_key[key] = score_case(cases[row["case"]], row, mode)
    require(len(identities) == 1, "expected exactly one model and configuration")
    require(len(by_key) == len(cases) * len(plan) * len(CONDITIONS), "incomplete paired grid")
    summary = {}
    for stratum in STRATA:
        pairs = [(key, i) for key, case in cases.items() if case["stratum"] == stratum for i in range(len(plan))]
        counts = {
            condition: {metric: sum(by_key[(*pair, condition)][metric] for pair in pairs) for metric in METRICS}
            for condition in CONDITIONS
        }
        transitions = {}
        for reference, treatment in (("raw", "indexed"), ("indexed", "mcp"), ("raw", "mcp")):
            table = Counter((by_key[(*pair, reference)]["exact"], by_key[(*pair, treatment)]["exact"]) for pair in pairs)
            transitions[f"{reference}_to_{treatment}"] = {
                "both_correct": table[True, True], "both_other": table[False, False],
                "gained": table[False, True], "lost": table[True, False],
            }
        summary[stratum] = {"pairs": len(pairs), "conditions": counts, "exact_transitions": transitions}
    return {"scope": "descriptive_paired_tasks", "schedule": plan, "strata": summary}
