"""Offline check of the H15 Terra extension. No generation or API credentials."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from scripts.h11_search import snapshot
from scripts.h13_score import citations, parse, rubric
from scripts.h15_compare import BASE, GUIDE, INTRO, KEY, project, render, restore
from scripts.rq3_api import execute
from scripts.rq3_standard import Standard


def anchors(doc):
    """H14 direct sites only. Process envelopes do not qualify."""
    found = set()

    def span(start, end):
        require(start[0] == end[0] and 0 < start[1] <= end[1], "location")
        code = doc["files"][str(start[0])]
        found.update(f"{code}:{n}" for n in range(start[1], end[1]+1))

    for item in doc["items"]:
        if item["source"]:
            span(item["source"], item["source"])
    for group in doc["facts"].values():
        for fact in group.values():
            span(*fact["span"])
            for guard in fact["guards"]:
                span(*guard["span"])
    for group in doc["decisions"].values():
        for row in group.values():
            for test in row.get("tests", {}).values():
                span(test["at"], test["at"])
            for write in row.get("writes", {}).values():
                span(*write["span"])
    return found


def replay(reports, root, folder):
    _, data = snapshot(reports, root)
    plan = json.loads((BASE.parent/"h15/plan.json").read_bytes())
    rows = [r for r in plan["prompts"] if r["a"] == "F"]
    tables = render(project(data))
    delivered = anchors(restore(tables, plan["canonical_sha256"]))
    answers = rubric()
    require([[bool(x & delivered) for x in row] for row in answers] ==
            json.loads((BASE.parent/"h14/anchors.json").read_bytes()), "anchor drift")
    body = "\n".join((KEY, GUIDE, tables))
    questions = json.loads((BASE/"questions.json").read_bytes())
    require(len(rows) == len(questions) == 12, "population")
    ids = set()
    for i, (_, question) in enumerate(questions):
        msg = f"{INTRO}\n{question}\n{body}"
        digest = sha256(msg.encode()).hexdigest()
        require((rows[i]["i"], rows[i]["sha"]) == (i, digest), "message drift")
        tag = f"{i}F"
        n = json.loads((folder/("count"+tag)).read_bytes())["input_tokens"]
        require(type(n) is int and 0 < n <= 20000, "input ceiling")
        api = Standard("gpt-6.1-terra", simulated=False)
        api.name = "h16-standard"
        api.tariff = replace(api.tariff, input_cap=n, output_cap=2048)
        require(api.tariff.reservation <= 30240000, "reservation")
        run = execute(folder/("db"+tag), [(str(i), "F", dict(id=digest, text=msg))],
                      api, api.tariff.reservation, "audit")
        r, = run["records"]
        require(r["response_id"] not in ids and r["input_tokens"] == n, "receipt drift")
        ids.add(r["response_id"])
        answer = parse(r["raw"].encode()) if r["status"] == "response" else None
        yield dict(i=i, arm="F", answer=answer, evidence=citations(answer, answers[i], delivered),
                   raw_sha256=sha256(r["raw"].encode()).hexdigest(),
                   **{k: r[k] for k in ("input_tokens", "output_tokens", "reasoning_tokens",
                                        "cost_nusd", "generation_ns", "status")})


if __name__ == "__main__":
    print(json.dumps(list(replay(*map(Path, sys.argv[1:]))), indent=2))
