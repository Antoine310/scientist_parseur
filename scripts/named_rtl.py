"""Line-preserving lexical baseline for named connections in candidate blocks."""
from collections import defaultdict
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from rtlprep.raw_anchors import lex
from scripts.cpu_blocks import read_files
from scripts.paired_cpu import CASES
from scripts.paired_ports import QUESTIONS, request
from scripts.parent_panel import sources
from scripts.port_answers import CPU, PANEL
from scripts.price_port_views import price
from scripts.rtl_blocks import retrieve


def spans(text, name, ports):
    tokens, _ = lex(text.encode())
    lines = [loc[0] for loc in tokens]
    words = [v[2] for v in tokens.values()]
    for i, word in enumerate(words):
        if word != name or words[i+1:i+2] != ["("]:
            continue
        depth = 1
        start = i+2
        for j in range(start, len(words)):
            w = words[j]
            if depth == 1 and w in (",", ")"):
                if words[start:start+1] == ["."] and start+1 < j and words[start+1] in ports:
                    yield words[start+1], lines[i], lines[start], lines[j-1]
                start = j+1
            depth += (w == "(") - (w == ")")
            if depth == 0:
                break


def select_ports(files, targets):
    wanted = defaultdict(set)
    for path, port in targets:
        wanted[path.split(".")[-1]].add(port)
    result, matches = {}, []
    for file, blocks in retrieve(files, targets)["blocks"].items():
        lines = files[file].splitlines()
        kept = set()
        for h in blocks:
            offset = h["first"]-1
            text = "\n".join(lines[offset:h["last"]])
            for port, header, lo, hi in spans(text, h["name"], wanted[h["name"]]):
                kept.add(offset+header)
                kept.update(range(offset+lo, offset+hi+1))
                matches.append([h["name"], port, file, offset+lo, offset+hi])
        if kept:
            result[file] = [f"{i} {lines[i-1]}" for i in sorted(kept)]
    return result, matches


def audit(files, targets, answers, prices, enc):
    excerpt, matches = select_ports(files, targets)
    hits = [sum(name == path.split(".")[-1] and p == port and f == file and lo <= line <= hi
                for name, p, f, lo, hi in matches)
            for (path, port), (_, file, line) in zip(targets, answers, strict=True)]
    msg = request(targets, "R1", encode(excerpt))
    tokens = {mode: row["tokens"] for mode, row in prices.items()}
    cost = price(enc, msg)
    tokens["R1c"] = cost["tokens"]
    return dict(excerpt=excerpt, matches=matches, hits=hits, tokens=tokens, message=cost)


def run(reports, core, rv, enc):
    prior = json.loads((reports/"rq-o8-views/requested.json").read_bytes())
    rows = {}
    for stem, root in (("0", None), ("1", None), ("cv32e40p", core), ("cva6-rv64", rv)):
        if root:
            files = read_files(reports, stem, root)
            cases, answers = CASES[stem], CPU[stem]
        else:
            files = {f: s.decode() for f, s in sources(int(stem)).items()}
            cases, answers = QUESTIONS, PANEL
        for k, targets in cases.items():
            name = stem+"/"+k
            require(prior[name]["targets"] == targets, "question drift")
            rows[name] = audit(files, targets, answers[k], prior[name]["prices"], enc)
    require(rows.keys() == prior.keys(), "population drift")
    return rows


if __name__ == "__main__":
    reports, core, rv, ranks = map(Path, sys.argv[1:])
    print(json.dumps(run(reports, core, rv, tokenizer(ranks)), sort_keys=True))
