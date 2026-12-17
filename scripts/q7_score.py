"""Strict offline scoring. Report invalid answers, abstentions and citations separately."""
import json


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def score(raw, expected, witnesses, stages):
    try:
        if not isinstance(raw, str) or len(raw) > 16384:
            raise ValueError
        data = json.loads(raw, object_pairs_hook=unique)
        if data == {"abstain": True} and data["abstain"] is True:
            return dict(status="abstained", correct=False)
        if not isinstance(data, dict) or set(data) != {"answer", "citations"}:
            raise ValueError
        values, cites = data["answer"], data["citations"]
        if not isinstance(values, list) or len(values) != len(expected) or not all(
                v is None or type(v) is int and 0 <= v < 16 for v in values):
            raise ValueError
        if not isinstance(cites, list) or not all(type(v) is int for v in cites) or len(set(cites)) != len(cites):
            raise ValueError
    except (ValueError, RecursionError):
        return dict(status="invalid", correct=False)
    hits = [a == b for a, b in zip(values, expected, strict=True)]
    covered = sum(bool(set(cites).intersection(group)) for group in witnesses)
    invalid = sorted(set(cites)-set().union(*witnesses))
    localized = covered == len(witnesses) and not invalid
    return dict(status="answered", correct=all(hits) and localized, exact=all(hits),
                outputs=all(hits[stages-1::stages]),
                intermediates=all(ok for i, ok in enumerate(hits) if (i+1) % stages) if stages > 1 else None,
                unknown_pattern=[v is None for v in values] == [v is None for v in expected],
                covered=covered, invalid_lines=invalid, localized=localized)
