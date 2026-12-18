"""Reproduce the two H14 controls and independently audit decoded tables."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from scripts.h11_search import snapshot
from scripts.h13_messages import BASE, FILES, INTRO
from scripts.h14_audit import audit
from scripts.h14_unfiltered import KEY, contexts, project
from scripts.h15_tables import render, restore

GUIDE = """PORT et FACT donnent [champs communs, colonnes des lignes suivantes].
_index conserve l'ordre des ports. Pour les symboles P3 = [parent,3],
C3 = [instance,3]. Un signal .x est relatif au parent.
Sous OWNER, timing et guards renvoient aux entrées TIMING et GUARD de
cette instance par numéro. lhs et rhs en texte sont des tokens séparés par
un espace. Le slot identifie le fait. Sous DECISIONS, chaque DECISION
donne [clés, décision locale partagée]. Les refus restent indéterminés."""


def compare(files, data, enc):
    root = BASE.parent/"h14"
    baseline = json.loads((root/"plan.json").read_bytes())
    views = contexts(files, data)
    original = project(data)
    tables = render(original)
    decoded = restore(tables, sha256(encode(original)).hexdigest())
    raw = encode(decoded)
    require(raw == encode(original), "non-reversible report")
    require(render(json.loads(raw)) == tables, "unstable serialization")
    evidence = audit(files, data, KEY+"\n"+raw.decode())
    require(evidence == json.loads((root/"anchors.json").read_bytes()), "anchor drift")
    views["F"] = "\n".join((KEY, GUIDE, tables))
    # Size control only. Without line numbers, the citation task changes.
    plain = "\n".join("\n".join([f, *files[f]]) for f in sorted(FILES.values()))
    questions = json.loads((BASE/"questions.json").read_bytes())

    def count(s):
        return len(enc.encode_ordinary(s))

    prompts = []
    for i, (_, question) in enumerate(questions):
        for arm, body in views.items():
            message = f"{INTRO}\n{question}\n{body}"
            prompts.append(dict(i=i, a=arm, n=count(message),
                                sha=sha256(message.encode()).hexdigest()))
    require([r for r in prompts if r["a"] != "F"] == baseline["prompts"], "control drift")
    return dict(encoder="cl100k_base", canonical_sha256=sha256(raw).hexdigest(),
                canonical_bytes=len(raw), table_sha256=sha256(tables.encode()).hexdigest(),
                body_tokens={a: count(text) for a, text in views.items()},
                unnumbered_body_tokens=count(plain), tables_only=count(tables),
                totals={a: sum(r["n"] for r in prompts if r["a"] == a) for a in views},
                prompts=prompts)


if __name__ == "__main__":
    reports, root, ranks = map(Path, sys.argv[1:])
    print(json.dumps(compare(*snapshot(reports, root), tokenizer(ranks)), indent=2))
