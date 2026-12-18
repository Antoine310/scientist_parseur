"""Build route messages using a leaf, a known hierarchical path and a hop count."""
import json
from pathlib import Path
import re
import sys

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from rtlprep.port_query import ascend, restrict
from rtlprep.port_reader import verify
from rtlprep.representation import digest, project, render
from scripts.check_routes import read
from scripts.named_rtl import select_ports
from scripts.paired_cpu import load
from scripts.paired_ports import GUIDES, numbered, select
from scripts.port_only import VIEWS
from scripts.price_port_views import price
from scripts.route_cases import CASES
from scripts.rtl_blocks import retrieve


def follow(files, query):
    """Stop at a missing/ambiguous name or non-simple physical connection."""
    path, port, depth = query
    kept, targets = {}, []
    for name in reversed(path.split(".")[1:]):
        if len(targets) == depth:
            break
        excerpt, matches = select_ports(files, [(name, port)])
        if len(matches) != 1:
            return kept, targets, "ambiguous" if matches else "unresolved"
        _, _, file, lo, hi = matches[0]
        if lo != hi:
            return kept, targets, "multiline"
        line = files[file].splitlines()[lo-1].split("//")[0]
        pattern = r"\."+re.escape(port)+r"\s*(?:\(\s*([a-zA-Z_][\w$]*)\s*\))?\s*,?"
        match = re.fullmatch(pattern, line.strip())
        if not match:
            return kept, targets, "unsupported"
        targets.append([name, port, file, lo])
        for f, lines in excerpt.items():
            kept[f] = sorted(set(kept.get(f, [])) | set(lines), key=lambda s: int(s.split()[0]))
        port = match[1] or port
    return kept, targets, "depth_reached" if len(targets) == depth else "short_path"


def prompt(query, mode, context):
    text = ("Given [leaf instance path, input port, hop count], walk outward through direct "
            "input port connections. Each actual local identifier becomes the next formal. "
            "Skip generate scopes. Return only a JSON array in leaf-to-root order, one "
            "[local identifier,file,line] per hop. Cite each connection. Use null for "
            "unresolved steps. Do not infer functional behavior. Query: ")
    guide = GUIDES[mode[:2]]
    if mode[:2] in VIEWS:
        guide += " Use the local suffix of signal. Records are not in traversal order."
    return text.encode()+encode(query)+b"\n"+guide.encode()+b"\n"+context


def contexts(files, doc, items, query):
    path, port, depth = query
    prefixes = [(path.rsplit(".", i)[0], port) for i in range(path.count("."))]
    blocks = retrieve(files, prefixes)
    excerpt, lexical, status = follow(files, query)
    raw = {"R0": numbered(files), "R1": numbered(select(files, prefixes)),
           "R1b": encode(blocks["excerpt"]), "R1c": encode(excerpt)}
    result = ascend(items, path, port, depth)
    require(result["stop"] == "depth_reached", "unqualified route")
    targets = [(r["instance"], r["port"]) for r in result["steps"]]
    paths = {p for p, _ in prefixes}
    broad = project(doc["scope"], [r for r in doc["records"] if r["instance"] in paths])
    narrow = restrict(doc, targets)
    for suffix, subset in [("", broad), ("p", narrow)]:
        for mode in VIEWS:
            buf = render(subset, mode)
            verify(mode, buf, digest(subset))
            raw[mode+suffix] = buf
    return raw, dict(lexical=lexical, status=status, candidates=blocks["candidates"],
                     wide=len(broad["records"]), narrow=len(narrow["records"]))


def audit(reports, roots, enc):
    from scripts.route_answers import ANSWERS

    rows = {}
    for stem, root in roots.items():
        doc, files = load(stem, reports, root)
        items = read(reports, stem)["items"]
        for key, query in CASES[stem].items():
            buffers, receipt = contexts(files, doc, items, query)
            prices = {}
            for mode, buf in buffers.items():
                cost = price(enc, prompt(query, mode, buf))
                cost["fits"] = [b for b in (2048, 8192) if cost["tokens"] <= b]
                if mode.startswith("R1"):
                    lines = json.loads(buf)
                    cost["anchors"] = [f"{n} {files[f].splitlines()[n-1]}" in lines.get(f, [])
                                       for _, f, n in ANSWERS[key]]
                prices[mode] = cost
            receipt["lexical_identity"] = [t[2:] for t in receipt["lexical"]] == [
                a[1:] for a in ANSWERS[key]]
            rows[key] = dict(query=query, prices=prices, **receipt)
    return rows


if __name__ == "__main__":
    reports, core, rv, ranks = map(Path, sys.argv[1:])
    print(json.dumps(audit(reports, {"cv32e40p": core, "cva6-rv64": rv}, tokenizer(ranks)),
                     sort_keys=True))
