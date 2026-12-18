"""Public development questions. Render only from the public targets."""
import json
from pathlib import Path
import re
import sys

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from rtlprep.port_reader import verify
from rtlprep.representation import digest, project, render
from scripts.parent_panel import sources
from scripts.port_views import panel
from scripts.price_port_views import price

QUESTIONS = {
    "single": [["fabric.a", "q"]],
    "siblings": [["fabric.a", "q"], ["fabric.b", "q"]],
    "internal": [["fabric.a.head", "q"], ["fabric.a.tail", "d"]],
    "nested": [["fabric.b.tail", "q"], ["fabric.b", "q"], ["fabric.bank.status", "d"]],
}
RAW = "Numbered RTL lines by file."
GUIDES = {
    "R0": RAW, "R1": RAW,
    "R2": "JSON port records. Source is [file,line,column].",
    "R3": "JSON [schema,scope,columns]. Each column is [pool,indices]. "
          "Row i uses pool[indices[i]], zero based. Source is [file,line,column].",
    "R4": "Tab separated JSON cells after metadata and column names. Source is [file,line,column].",
}


def select(files, targets):
    names = {path.rsplit(".", 1)[-1] for path, _ in targets}
    exp = re.compile(r"(?<![\w$])(?:"+"|".join(map(re.escape, sorted(names)))+r")(?![\w$])")
    return {f: v for f, v in files.items() if exp.search(v)}


def numbered(files):
    return encode({f: [f"{i} {line}" for i, line in enumerate(s.splitlines(), 1)]
                   for f, s in files.items()})


def request(targets, mode, context):
    question = ("For each [instance,port] in order, identify the connected expression in "
                "the immediate parent, without hierarchy prefix or spaces, including bit index. "
                "Cite the connection line. Return only a JSON array of [expression,file,line] "
                "triples, using null for any unsupported answer. Do not infer behavior. Targets: ")
    guide = GUIDES[mode]
    if mode not in ("R0", "R1"):
        guide += " Use signal's local name plus selection if present."
    return question.encode()+encode(targets)+b"\n"+guide.encode()+b"\n"+context


def prepare(files, doc, targets):
    paths = {path for path, _ in targets}
    subset = project(doc["scope"], [r for r in doc["records"] if r["instance"] in paths])
    keys = {(r["instance"], r["port"]) for r in subset["records"]}
    require(len(set(map(tuple, targets))) == len(targets)
            and all(tuple(t) in keys for t in targets), "target drift")
    chosen = select(files, targets)
    contexts = {"R0": numbered(files), "R1": numbered(chosen)}
    for mode in ("R2", "R3", "R4"):
        contexts[mode] = render(subset, mode)
    return contexts, digest(subset), sorted(chosen)


def receipt(enc, files, doc, targets, expected):
    contexts, sha, chosen = prepare(files, doc, targets)
    arms = {}
    for mode, buf in contexts.items():
        if mode not in ("R0", "R1"):
            rows = verify(mode, buf, sha)["records"]
            index = {(r["instance"], r["port"]): r for r in rows}
            actual = []
            for t in targets:
                r = index[tuple(t)]
                require(not r["refusal"], "refused connection")
                actual.append([r["signal"].rsplit(".", 1)[-1]+(r["selection"] or ""),
                               *r["source"][:2]])
            require(actual == expected, "answer drift")
        msg = request(targets, mode, buf)
        cost = price(enc, msg)
        arms[mode] = dict(message=cost, fits=[b for b in (2048, 8192) if cost["tokens"] <= b])
    return dict(targets=targets, projection=sha, selected=chosen, arms=arms,
                target_files_present=all(f in chosen for _, f, _ in expected))


def run(graphs, enc):
    from scripts.port_answers import PANEL

    result = {}
    for tag in (0, 1):
        files = {f: raw.decode() for f, raw in sources(tag).items()}
        doc = panel(graphs[str(tag)], tag)
        for key, targets in QUESTIONS.items():
            result[f"{tag}/{key}"] = receipt(enc, files, doc, targets, PANEL[key])
    return result


if __name__ == "__main__":
    print(json.dumps(run(json.loads(Path(sys.argv[1]).read_bytes()),
                         tokenizer(Path(sys.argv[2]))), sort_keys=True))
