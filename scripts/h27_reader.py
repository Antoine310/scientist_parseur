"""Standard-library-only verifier. Reconstruct the direct payload from shared controls."""
import json
from hashlib import sha256


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode()


def check(ok):
    if not ok:
        raise ValueError("invalid or unverified control context")


def restore(raw: bytes, reference: str) -> bytes:
    """reference authenticates all expanded fields, not just the set of cited slots."""
    check(0 < len(raw) <= 16*1024**2)
    obj = json.loads(raw)
    check(type(obj) is dict and canonical(obj) == raw)
    table = "guards" in obj
    expect = {"meta", "columns", "path", "action", "writes", "actions"}
    check(set(obj) == (expect | {"guards"} if table else expect))
    check(obj["columns"] == "slot op_at lhs op rhs path" and obj["action"] == "kind at words path")
    path = "at role header labels"
    check(obj["path"] == ("guards[index0] role | guards=at header labels" if table else path))
    guards, used = obj.get("guards", []), set()
    check(type(guards) is list and len({canonical(g) for g in guards}) == len(guards))
    weights = [len(canonical(g)) for g in guards]
    budget = 32*1024**2

    def unroll(item):
        nonlocal budget
        check(type(item) is list and item and type(item[-1]) is list)
        if not table:
            return item
        trail = []
        for i, role in item[-1]:
            check(type(i) is int and 0 <= i < len(guards) and i <= len(used))
            used.add(i)
            at, words, labels = guards[i]
            budget -= weights[i]
            check(budget >= 0)
            trail.append([at, role, words, labels])
        return [*item[:-1], trail]

    check(type(obj["writes"]) is list and obj["writes"] and type(obj["actions"]) is list)
    rows = []
    for r in obj["writes"]:
        check(type(r) is list and len(r) == 6 and type(r[0]) is int and r[0] >= 0
              and (not rows or r[0] > rows[-1][0]))
        rows.append(unroll(r))
    check(type(obj["actions"]) is list and all(type(a) is list and len(a) == 4 for a in obj["actions"]))
    actions = [unroll(a) for a in obj["actions"]]
    check(len(used) == len(guards) and len(rows)*len(canonical(actions)) <= 16*1024**2)
    result = canonical(dict(meta=obj["meta"], columns=obj["columns"]+" actions", action=obj["action"],
                            path=path, writes=[[*row, actions] for row in rows]))
    check(sha256(result).hexdigest() == reference)
    return result
