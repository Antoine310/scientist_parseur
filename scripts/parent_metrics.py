"""Score the common projection; keep native evidence costs separate."""
from statistics import median

from rtlprep.native_ledger import require
from scripts.parent_context import charge

SENSITIVE = {"marker", "bypass"}


def score(answers, expected):
    require(answers.keys() == expected.keys() and SENSITIVE < expected.keys(), "targets")
    rows = {}
    for name in sorted(expected):
        truth, found = set(expected[name]), set(answers[name])
        require(len(found) == len(answers[name]), "duplicate owner")
        rows[name] = dict(common=sorted(found & truth), missing=sorted(truth-found),
                          added=sorted(found-truth), exact=truth == found)
    result = {"questions": rows}
    for key, names in [("stable", rows.keys()-SENSITIVE), ("sensitive", SENSITIVE), ("all", rows)]:
        result[key] = dict(n=len(names), exact=sum(rows[k]["exact"] for k in names),
                           **{field: sum(len(rows[k][field]) for k in names)
                              for field in ("common", "missing", "added")})
    return result


def totals(rows):
    result = {field: sum(row[field] for row in rows.values()) for field in ("query", "native")}
    result["total"] = result["query"]+result["native"]
    if all("projected" in row for row in rows.values()):
        result["projected"] = sum(row["projected"] for row in rows.values())
        result["projected_total"] = result["query"]+result["projected"]
    return result


def evaluate(enc, panel):
    results = {}
    for arm in ("raw", "lexical", "rtlprep", "kgraph"):
        if arm in panel["trials"]:
            runs = panel["trials"][arm]
            costs = []
            for run in runs:
                rows = {k: charge(enc, k, reply, run["parents"][k])
                        for k, reply in run["rows"].items()}
                costs.append(dict(per_target=rows, **totals(rows)))
            result = dict(costs=costs, median_build_ns=median(t["build_ns"] for t in runs))
        else:
            rows = {k: r[arm] for k, r in panel["witnesses"].items()}
            result = dict(costs=[totals(rows)], median_build_ns=None)
        if arm != "raw":
            answers = {k: row["parents"] for k, row in rows.items()}
            for scope in ("syntax", "active"):
                result[scope] = score(answers, panel["oracle"][scope])
        results[arm] = result
    return results
