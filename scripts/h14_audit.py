"""Independent reverse selection by source, then H13 citation availability."""
from collections import Counter
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.h11_search import snapshot
from scripts.h13_score import FILES, rubric
from scripts.h14_unfiltered import contexts


def audit(files, data, body):
    doc = json.loads(body.split("\n", 1)[1])
    ids = {i: k for i, path in enumerate(data["files"]) for k, name in FILES.items() if path == name}
    require(doc["files"] == {str(i): k for i, k in ids.items()}, "legend")
    ports = [r for r in data["items"] if r["source"] and r["source"][0] in ids]
    require(Counter(map(encode, ports)) == Counter(map(encode, doc["items"])), "ports")
    facts = {}
    anchors = set()

    def add(start, end):
        i, a, _ = start
        j, b, _ = end
        require(i == j and 1 <= a <= b <= len(files[FILES[ids[i]]]), "span")
        anchors.update(f"{ids[i]}:{n}" for n in range(a, b+1))

    for r in ports:
        add(r["source"], r["source"])
    for owner, group in data["facts"].items():
        for key, fact in group.items():
            if fact.get("span") and fact["span"][0][0] in ids:
                facts.setdefault(owner, {})[key] = fact
                add(*fact["span"])
                for guard in fact["guards"]:
                    add(*guard["span"])
    require(encode(facts) == encode(doc["facts"]), "facts")
    decisions = {k: data["decisions"].get(k, {}) for k in facts}
    require(encode(decisions) == encode(doc["decisions"]), "decisions")
    for group in decisions.values():
        for decision in group.values():
            for test in decision.get("tests", {}).values():
                add(test["at"], test["at"])
            for write in decision.get("writes", {}).values():
                add(*write["span"])
    return [[bool(anchors & accepted) for accepted in row] for row in rubric()]


if __name__ == "__main__":
    sources, report = snapshot(*map(Path, sys.argv[1:]))
    print(json.dumps(audit(sources, report, contexts(sources, report)["E"])))
