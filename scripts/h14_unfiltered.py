"""Offline H13 control. All in-scope native records, independent of questions."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from scripts.h11_search import numbered, snapshot
from scripts.h13_messages import BASE, FILES, INTRO, PARENT

SCOPE = {PARENT: "I", PARENT+".i_scoreboard": "S",
         PARENT+".i_issue_read_operands": "O"}
KEY = "Coordonnées [fichier,ligne,colonne]. Utilise les codes S/I/O pour les citations. Les références hors périmètre restent externes."


def project(data: dict) -> dict:
    """Select by elaborated owner, cross-check independently by physical file."""
    ids = {code: data["files"].index(path) for code, path in FILES.items()}
    require(len(set(ids.values())) == 3, "file identity")
    ports = []
    for row in data["items"]:
        at = row["source"]
        if row["parent"] in SCOPE:
            require(at is None or at[0] == ids[SCOPE[row["parent"]]], "port origin")
            ports.append(row)
        else:
            require(at is None or at[0] not in ids.values(), "unexpected port owner")
    for owner, facts in data["facts"].items():
        for slot, fact in facts.items():
            span = fact.get("span")
            if owner in SCOPE:
                require(fact["instance"] == owner and str(fact["slot"]) == slot, "identity")
                if span:
                    require(len(span) == 2 and all(p[0] == ids[SCOPE[owner]] for p in span),
                            "fact origin")
            else:
                require(not span or span[0][0] not in ids.values(), "unexpected fact owner")
    return dict(schema=data["schema"], configuration_id=data["configuration_id"],
                files={str(i): k for k, i in ids.items()}, items=ports,
                facts={k: data["facts"][k] for k in SCOPE},
                decisions={k: data["decisions"].get(k, {}) for k in SCOPE})


def contexts(files: dict, data: dict) -> dict:
    raw = numbered(files, FILES.values(), None)
    return {"A": raw, "E": KEY+"\n"+encode(project(data)).decode()}


def plan(files: dict, data: dict, enc) -> dict:
    contexts_by_arm = contexts(files, data)
    questions = json.loads((BASE/"questions.json").read_bytes())
    original = [r for r in json.loads((BASE/"plan.json").read_bytes()) if r["a"] == "A"]
    rows = []
    for i, (_, question) in enumerate(questions):
        for arm, body in contexts_by_arm.items():
            prompt = f"{INTRO}\n{question}\n{body}"
            row = dict(i=i, a=arm, n=len(enc.encode_ordinary(prompt)),
                       sha=sha256(prompt.encode()).hexdigest())
            rows.append(row)
    require([r for r in rows if r["a"] == "A"] == original, "baseline changed")
    doc = json.loads(contexts_by_arm["E"].split("\n", 1)[1])
    counts = {}
    for family in ("items", "facts", "decisions"):
        records = doc[family] if family == "items" else [
            v for group in doc[family].values() for v in group.values()]
        counts[family] = dict(Counter(r["status"] for r in records))
    return dict(encoder="cl100k_base", counts=counts, prompts=rows,
                totals={a: sum(r["n"] for r in rows if r["a"] == a) for a in contexts_by_arm})


if __name__ == "__main__":
    reports, root, ranks = map(Path, sys.argv[1:])
    print(json.dumps(plan(*snapshot(reports, root), tokenizer(ranks)), indent=2))
