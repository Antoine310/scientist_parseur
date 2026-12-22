"""R1b candidate retrieval by physical tokens, before preprocessing."""
from collections import Counter
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from rtlprep.raw_anchors import lex
from scripts.paired_ports import QUESTIONS, request, select
from scripts.parent_panel import sources
from scripts.price_port_views import price


def candidates(raw, names):
    tokens, diagnostics = lex(raw)
    lines = [loc[0] for loc in tokens]
    kinds = [t[1] for t in tokens.values()]
    words = [t[2] for t in tokens.values()]
    stack, pairs = [], {}
    for i, word in enumerate(words):
        if word == "(":
            stack.append(i)
        elif word == ")" and stack:
            left = stack.pop()
            pairs[left] = i
            pairs[i] = left
        elif word == ";":
            stack.clear()
    hits = []
    for i, word in enumerate(words):
        if word not in names or kinds[i] != "Identifier" or words[i+1:i+2] != ["("]:
            continue
        end = pairs.get(i+1)
        if end is None or words[end+1:end+2] != [";"]:
            continue
        start = i-1
        if start >= 0 and words[start] == ")":
            left = pairs.get(start)
            if left is None or left < 2 or words[left-1] != "#":
                continue
            start = left-2
        if start < 0 or kinds[start] != "Identifier":
            continue
        hits.append(dict(name=word, first=lines[start], last=lines[end+1]))
    return hits, diagnostics


def retrieve(files, targets):
    """Reuse the lexical file filter. No elaborated path resolution."""
    names = {path.rsplit(".", 1)[-1] for path, _ in targets}
    blocks, diagnostics, excerpt = {}, {}, {}
    counts = Counter()
    for file, text in select(files, targets).items():
        hits, diagnostics[file] = candidates(text.encode(), names)
        if hits:
            blocks[file] = hits
            counts.update(h["name"] for h in hits)
            lines = text.splitlines()
            kept = {i for h in hits for i in range(h["first"], h["last"]+1)}
            excerpt[file] = [f"{i} {lines[i-1]}" for i in sorted(kept)]
    return dict(blocks=blocks, diagnostics=diagnostics, excerpt=excerpt,
                candidates={k: counts[k] for k in sorted(names)})


def message(targets, result):
    return request(targets, "R1", encode(result["excerpt"]))


def measure(files, questions, enc):
    out = {}
    for key, targets in questions.items():
        result = retrieve(files, targets)
        out[key] = dict(targets=targets, message=price(enc, message(targets, result)), **result)
    return out


if __name__ == "__main__":
    enc = tokenizer(Path(sys.argv[1]))
    rows = {}
    for tag in (0, 1):
        files = {f: raw.decode() for f, raw in sources(tag).items()}
        rows.update({f"{tag}/{k}": v for k, v in measure(files, QUESTIONS, enc).items()})
    require(len(rows) == 8, "panel population")
    print(json.dumps(rows, sort_keys=True))
