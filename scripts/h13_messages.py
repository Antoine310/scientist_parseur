"""Public development corpus. No answer key imported by the builder."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re

from rtlprep.native_ledger import require
from scripts.h11_search import numbered
from scripts.h12_messages import expand

BASE = Path(__file__).resolve().parents[1]/"benchmarks/h13"
FILES = dict(S="core/scoreboard.sv", I="core/issue_stage.sv", O="core/issue_read_operands.sv")
PARENT = "cva6.issue_stage_i"
TOPIC = re.compile(r"\b(?:fwd\w*|still_issued\w*|issued|cancelled|mem_[nq]|"
                   r"issue_pointer\w*|commit_pointer\w*|num_commit|issue_ack\w*|"
                   r"issue_full|forward_rs1|rs1_\w*|stall_raw|idx_hzd_rs1)\b")
INTRO = """CVA6 RV64 cv64a6_imafdc_sv39. Huit entrées, deux ports de commit,
une émission, logique binaire, pas de macro ni de coprocesseur actif dans ces cas.
Pas de flush, exception ou blocage annexe sauf indication. Extraits potentiellement
discontinus, les sites sont des candidats structurels. Ne pas inventer d'intention.
Explique en français à un ingénieur. Uniquement un objet JSON avec deux clés :
facts, liste de trois réponses courtes dans l'ordre demandé (chaînes, 30 mots
environ chacune, null si information insuffisante), et refs, liste de trois
citations, une ligne décisive par réponse, format "S:123" ou null si inconnue.
S=scoreboard.sv, I=issue_stage.sv, O=issue_read_operands.sv. Pas de Markdown."""


def views(files, data):
    sources = {f: files[f] for f in FILES.values()}
    selected = defaultdict(set)
    for f, lines in sources.items():
        matches = {i for i, line in enumerate(lines, 1)
                   if TOPIC.search(line.split("//")[0])}
        selected[f].update(expand(lines, matches))
    yield "A", selected, numbered(sources, selected, None)
    yield "B", selected, numbered(sources, selected, 0)
    core, rich = defaultdict(set), defaultdict(set)
    notes = set()

    def mark(target, start, end):
        f = data["files"][start[0]]
        require(start[0] == end[0] and 0 < start[1] <= end[1] <= len(files[f]), "span")
        if f in sources:
            target[f].update(range(start[1], end[1]+1))

    for row in data["items"]:
        if row["parent"] != PARENT or not row.get("signal") or not row.get("source"):
            continue
        if TOPIC.search(row["port"]) or TOPIC.search(row["signal"]):
            mark(core, row["source"], row["source"])
            notes.add(f"{row['instance'].split('.')[-1]}.{row['port']} "
                      f"{row['direction']} {row['signal'].split('.')[-1]}")
    for path in (PARENT+".i_scoreboard", PARENT+".i_issue_read_operands"):
        for fact in data["facts"][path].values():
            if fact["status"] != "physical" or not TOPIC.search(" ".join(fact["lhs"]+fact["rhs"])):
                continue
            mark(core, *fact["span"])
            for guard in fact["guards"]:
                mark(rich, *guard["span"])
                notes.add(f"{path.split('.')[-1]} write {fact['span'][0][1]} "
                          f"if {guard['span'][0][1]}={guard['arm']}")
    yield "C", core, numbered(sources, core, 0)
    for f, lines in sources.items():
        rich[f].update(core[f])
        rich[f].update(i for i in selected[f] if lines[i-1].split("//")[0].strip())
    yield "D", rich, "\n".join(sorted(notes))+"\n"+numbered(sources, rich, 0)


def messages(files, data):
    contexts = {a: text for a, _, text in views(files, data)}
    for i, (_, question) in enumerate(json.loads((BASE/"questions.json").read_bytes())):
        for a in "ABCD"[i%4:]+"ABCD"[:i%4]:
            yield i, a, f"{INTRO}\n{question}\n{contexts[a]}"


def manifest(files, data, enc):
    return [dict(i=i, a=a, n=len(enc.encode_ordinary(text)), sha=sha256(text.encode()).hexdigest())
            for i, a, text in messages(files, data)]
