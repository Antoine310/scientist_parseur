"""Audit already frozen contexts. Never use keys to decide which entries to render."""
from collections import Counter
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.net_context import crossing
from rtlprep.operator_lookup import encode
from scripts.h11_messages import INSTRUCTION
from scripts.h11_score import keys
from scripts.h11_search import QUESTIONS, snapshot
from scripts.h15_tables import restore, render
from scripts.h17_scopes import LEGEND, digest, project

BASE = QUESTIONS.parent.parent/"h17"


def reconcile(data, names, doc):
    ids = {i: f for i, f in enumerate(data["files"]) if f in names}
    require({str(i): f for i, f in ids.items()} == doc["files"], "file legend")
    ports = [r for r in data["items"] if r["source"] and r["source"][0] in ids]
    require(encode(ports) == encode(doc["items"]), "physical ports")
    facts = {}
    for owner, group in data["facts"].items():
        for key, fact in group.items():
            if fact["span"][0][0] in ids:
                facts.setdefault(owner, {})[key] = fact
    require(encode(facts) == encode(doc["facts"]), "physical facts")
    decisions = {k: data["decisions"].get(k, {}) for k in facts}
    require(encode(decisions) == encode(doc["decisions"]), "physical decisions")


def witnesses(doc, net, sink, key):
    driver, receiver = crossing(doc, "cva6", net, sink)

    def locate(at):
        return f"{doc['files'][str(at[0])]}:{at[1]}"

    links = [row["port"] == port and locate(row["source"]) == ref
             for row, port, ref in zip((driver, receiver), key["ports"],
                                       key["citations"][:2], strict=True)]
    writes = []
    for owner, slot in driver["writers"]:
        fact = doc["facts"][owner][str(slot)]
        require(owner == driver["instance"] and fact["lhs"] == [driver["port"]]
                and fact["status"] == "physical", "writer")
        writes.append(locate(fact["span"][0]))
    return links + [key["citations"][2] in writes]


def audit(reports, root):
    _, data = snapshot(reports, root)
    questions = json.loads(QUESTIONS.read_bytes())
    rows = json.loads((BASE/"plan.json").read_bytes())["rows"]
    answers = list(keys(root))
    results = {}
    cache = {}
    for row in rows:
        names = tuple(row["files"])
        if names not in cache:
            text = render(project(data, names))
            doc = restore(text)
            reconcile(data, names, doc)
            cache[names] = (LEGEND+text, doc)
        body, doc = cache[names]
        i = row["i"]
        net, sink, scenario = questions[i]
        header = f"{INSTRUCTION}\nNet {net}, instance {sink}. {scenario}\n"
        require(net == row["net"] and digest(body) == row["context_sha"]
                and digest(header+body) == row["table_sha"], "message drift")
        results.setdefault(row["scope"], {})[i] = witnesses(doc, net, sink, answers[i])
    require(Counter(row["scope"] for row in rows) ==
            Counter(original=12, receiver=12, union=12), "scopes")
    require(all(set(v) == set(range(12)) for v in results.values()), "missing case")
    return results


if __name__ == "__main__":
    print(json.dumps(audit(*map(Path, sys.argv[1:])), indent=2))
