"""R1d syntax-only comparison. Never infer activity from a block label."""
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from rtlprep.scope_sites import enclosing, named_blocks
from scripts.cpu_blocks import read_files
from scripts.price_port_views import price
from scripts.route_cases import CASES
from scripts.route_cost import follow, prompt
from scripts.rtl_blocks import retrieve


def scoped(files, query):
    path, port, depth = query
    parts = path.split(".")
    kept = {}
    labels = []
    instances = []
    while len(instances) < depth:
        if len(parts) < 2:
            return {}, [], "short_path"
        name = parts.pop()
        blocks = retrieve(files, [(name, port)])["blocks"]
        hits = [(f, h) for f, rows in blocks.items() for h in rows]
        if len(hits) != 1:
            return {}, [], "ambiguous" if hits else "unresolved"
        file, block = hits[0]
        scopes = enclosing(named_blocks(files[file]), block["first"], block["last"])
        if scopes is None:
            return {}, [], "scope_unavailable"
        for scope in reversed(scopes):
            if len(parts) < 2 or parts.pop() != scope["name"]:
                return {}, [], "scope_mismatch"
            n = scope["first"]
            kept.setdefault(file, []).append(f"{n} {scope['header']}")
            labels.append([file, n, scope["name"]])
        instances.append(name)
    reduced = ".".join([*parts, *reversed(instances)])
    excerpt, steps, status = follow(files, (reduced, port, depth))
    for f, lines in kept.items():
        excerpt[f] = sorted(set(excerpt.get(f, [])) | set(lines), key=lambda s: int(s.split()[0]))
    return excerpt, labels, status


def compare(reports, roots, enc):
    from scripts.route_answers import ANSWERS

    original = json.loads((reports/"rq-o8-views/route-cost.json").read_bytes())
    rows = {}
    for stem, root in roots.items():
        files = read_files(reports, stem, root)
        for key, query in CASES[stem].items():
            excerpt, labels, status = scoped(files, query)
            msg = prompt(query, "R1b", encode(excerpt))
            anchors = [f"{n} {files[f].splitlines()[n-1]}" in excerpt.get(f, [])
                       for _, f, n in ANSWERS[key]]
            require(original[key]["query"] == list(query), "changed route")
            rows[key] = dict(status=status, labels=labels, anchors=anchors, excerpt=excerpt,
                             message=price(enc, msg), previous=original[key]["prices"]["R1c"])
    return rows


if __name__ == "__main__":
    reports, core, rv, ranks = map(Path, sys.argv[1:])
    print(json.dumps(compare(reports, {"cv32e40p": core, "cva6-rv64": rv}, tokenizer(ranks)),
                     sort_keys=True))
