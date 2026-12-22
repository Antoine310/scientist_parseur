"""Offline file-matched H11 inputs. No answer key, signal filter inside files or API."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from scripts.h11_messages import INSTRUCTION
from scripts.h11_search import QUESTIONS, numbered, search, snapshot
from scripts.h15_compare import GUIDE
from scripts.h15_tables import render, restore

LEGEND = ("Coordonnées [fichier,ligne,colonne]. META.files associe les numéros aux chemins. "
          "Les références hors périmètre restent externes.\n"+GUIDE+"\n")

# Single-instance modules in this pinned configuration only. Module, definition,
# instance line in its immediate parent. No question-specific port or writer.
SOURCES = {
    "cva6": ("core/cva6.sv", None),
    "cva6.i_frontend": ("core/frontend/frontend.sv", 712),
    "cva6.id_stage_i": ("core/id_stage.sv", 754),
    "cva6.issue_stage_i": ("core/issue_stage.sv", 893),
    "cva6.issue_stage_i.i_issue_read_operands": ("core/issue_read_operands.sv", 257),
    "cva6.ex_stage_i": ("core/ex_stage.sv", 1004),
    "cva6.commit_stage_i": ("core/commit_stage.sv", 1158),
    "cva6.csr_regfile_i": ("core/csr_regfile.sv", 1222),
    "cva6.controller_i": ("core/controller.sv", 1389),
}


def check_sources(files):
    for owner, (name, line) in SOURCES.items():
        module = Path(name).stem
        require(sum(bool(re.match(r"^\s*module\s+"+module+r"\b", s))
                    for s in files[name]) == 1, "module definition")
        if line is not None:
            parent, instance = owner.rsplit(".", 1)
            lines = files[SOURCES[parent][0]]
            require(re.match(r"^\s*\)\s+"+instance+r"\s*\(", lines[line-1]), "instance")
            declarations = re.findall(r"^\s*(\w+)\s*#\s*\(",
                                      "\n".join(lines[:line-1]), re.MULTILINE)
            require(declarations and declarations[-1] == module, "module binding")


def project(data, names):
    """Cross-check whole owners against physical provenance, fail on drift."""
    require(names and len(set(names)) == len(names), "empty or duplicate scope")
    owners = {k: v[0] for k, v in SOURCES.items() if v[0] in names}
    require(set(owners.values()) == set(names), "unknown source")
    ids = {k: data["files"].index(f) for k, f in owners.items()}
    files = {str(i): owners[k] for k, i in ids.items()}
    items = []
    for row in data["items"]:
        at = row["source"]
        parent = row["parent"]
        if parent in owners:
            require(at and at[0] == ids[parent], "unlocated or misplaced port")
            items.append(row)
        else:
            require(not at or str(at[0]) not in files, "unmapped port")
    for owner, group in data["facts"].items():
        for key, fact in group.items():
            span = fact["span"]
            if owner in owners:
                require(fact["instance"] == owner and key == str(fact["slot"]), "identity")
                require(len(span) == 2 and all(p[0] == ids[owner] for p in span), "fact origin")
            else:
                require(all(str(p[0]) not in files for p in span), "unmapped fact")
    facts = {k: data["facts"][k] for k in owners}
    decisions = {k: data["decisions"].get(k, {}) for k in owners}
    require(all(set(v) <= set(facts[k]) for k, v in decisions.items()), "orphan decision")
    return dict(schema=data["schema"], configuration_id=data["configuration_id"],
                files=files, items=items, facts=facts, decisions=decisions)


def digest(text):
    return sha256(text.encode()).hexdigest()


def plan(files, data, enc):
    check_sources(files)
    historical = [r for r in json.loads(QUESTIONS.with_name("plan.json").read_bytes())
                  if r["a"] == "A"]
    questions = json.loads(QUESTIONS.read_bytes())
    require(len(historical) == len(questions) == 12, "population")
    scopes = []
    for net, sink, _ in questions:
        names = set(search(files, net))
        receiver = SOURCES["cva6."+sink][0]
        require(receiver not in names, "receiver already in H11")
        scopes.append((names, names | {receiver}))
    union = set.union(*(pair[1] for pair in scopes))

    def count(s):
        return len(enc.encode_ordinary(s))

    @lru_cache(maxsize=None)
    def bodies(names):
        doc = project(data, names)
        tables = render(doc)
        require(encode(restore(tables)) == encode(doc), "round trip")
        plain = "\n".join("\n".join([f, *files[f]]) for f in names)
        return numbered(files, names, None), LEGEND+tables, count(plain)

    rows = []
    for i, (net, sink, scenario) in enumerate(questions):
        header = f"{INSTRUCTION}\nNet {net}, instance {sink}. {scenario}\n"
        for label, names in zip(("original", "receiver", "union"), (*scopes[i], union), strict=True):
            raw, view, plain = bodies(tuple(sorted(names)))
            a, f = header+raw, header+view
            if label == "original":
                old = historical[i]
                require((i, digest(a), count(a)) == (old["i"], old["sha"], old["n"]),
                        "H11 baseline drift")
            rows.append(dict(i=i, net=net, scope=label, files=sorted(names),
                             raw_sha=digest(a), table_sha=digest(f), raw=count(a), table=count(f),
                             raw_body=count(raw), plain_body=plain, table_body=count(view),
                             context_sha=digest(view)))
    return dict(encoder="cl100k_base", rows=rows)


if __name__ == "__main__":
    reports, root, ranks = map(Path, sys.argv[1:])
    print(json.dumps(plan(*snapshot(reports, root), tokenizer(ranks)), indent=2))
