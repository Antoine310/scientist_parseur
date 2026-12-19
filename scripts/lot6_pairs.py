"""Descriptive within-query contrasts. Budget admission is separate from task success."""
from collections import Counter
from itertools import product

from rtlprep.native_ledger import require


def paired(rows: list, arms: list, channel: str, caps: list, gold: dict) -> dict:
    left, right = arms
    result = {}
    seen = set()
    for cap in caps:
        admission, quality = Counter(), Counter()
        changes, joint = [], []
        seen.clear()
        for row in rows:
            key = row["query"]["owner"], row["query"]["port"]
            require(key in gold and key not in seen, "duplicate or unknown pair")
            seen.add(key)
            a, b = [row[channel][m] for m in arms]
            eligible = cap in a["fits"], cap in b["fits"]
            label = {(True, True): "both", (True, False): "left_only",
                     (False, True): "right_only", (False, False): "neither"}
            admission[label[eligible]] += 1
            delta = b["tokens"] - a["tokens"]
            changes.append(delta)
            if all(eligible):
                joint.append(delta)
            if channel == "search":
                # All planned pairs. A budget rejection cannot count as a correct empty answer.
                good = tuple(fits and set(gold[key]["lines"][m]) == set(gold[key]["expected"])
                             for m, fits in zip((left, right), eligible))
                quality[label[good]] += 1
        require(seen and seen == gold.keys(), "unpaired queries")
        result[str(cap)] = dict(admission=admission, retrieval=quality or None,
                                attempted_delta=sum(changes), common_delta=sum(joint) if joint else None,
                                smaller=sum(d < 0 for d in changes), larger=sum(d > 0 for d in changes),
                                equal=changes.count(0))
    return result


def slots(spec: dict) -> list:
    """Anonymous positions for a future two-arm comparison, no corpus or model access."""
    require(spec["status"] == "blocked" and spec["orders"] == ["forward", "reverse"], "schedule guard")
    cells = product(spec["tasks"], spec["strata"], range(spec["families_per_cell"]),
                    range(spec["configurations_per_family"]), range(spec["prompts_per_configuration"]))
    return [dict(cell=cell, repetition=rep, first=(i+rep) % 2)
            for i, cell in enumerate(cells) for rep in range(2)]
