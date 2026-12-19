"""Audit all syntax events, every subtree interval, both link populations and physical tokens."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from rtlprep.raw_anchors import lex, source_bytes
from rtlprep.syntax_map import build, SCHEMA, NO_SYNTAX, DETACHED
from rtlprep.syntax_evidence import supplement
from scripts.h19_oracle import panel
from scripts.h23_linkcheck import rebind, verify_supplement, verify_identities
from scripts.h21_audit import load

# Frozen H22 catalogue, syntax visit and independent subtree lengths respectively.
PINS = {
    "cv32e40p": ("50c13faf890a5e6f2d7d324e345cbb6ee866573bdd1cc44ccdde37403a4f2097",
                 "688adb9e1966f37c89e542b4797dfedc1a1d43d2ca23de9b3dc90d74f62d5c23",
                 "f35a061ae7000279c4535c98a299e595524ef37091202a43e297c4b8b0de0e28"),
    "cva6-rv64": ("d0daad6f453133a1b85aa85ee14109ca46bfaa508114162c3ce77012701b5914",
                  "7fb4fb7dba409b4e98d264c23b938ff1bbd8e04277c39969a6ddadb5fdd42068",
                  "2f3bf4d2948e19635fe1180ec84ce0cf955548a319e701980a69b8bebd3554c6"),
}


IMPLICIT = {
    "cv32e40p": "24153208a6625e911b79dd58f2b1008f193fa798a7462d14ae1862332df8cd4a",
    "cva6-rv64": "3b26ea8c61a06f1c8e9c7238de25ef7d9d54774455d93651ce358289c166929c",
}


def events(nodes: list, tokens: list) -> list:
    ordered, cursor = [], 0
    for i, (kind, parent, start, end) in enumerate(nodes):
        require(type(start) is int and type(end) is int and cursor <= start <= end <= len(tokens),
                "syntax bounds")
        if parent is not None:
            require(type(parent) is int and 0 <= parent < i and nodes[parent][3] >= end, "syntax parent")
        ordered.extend(tokens[cursor:start])
        ordered.append([kind, parent])
        cursor = start
    ordered.extend(tokens[cursor:])
    return ordered


def associations(data: dict, gaps: dict) -> tuple:
    counts, links = defaultdict(Counter), Counter()
    ref = data["census"]
    require(data["links"].keys() == data["outside"].keys() == gaps["rows"].keys() ==
            gaps["outside"].keys() == ref["instances"].keys(), "missing instance")

    def add(family, at, node):
        require(type(node) is int and NO_SYNTAX <= node < len(data["nodes"]), "link bounds")
        name = "no_syntax" if node == NO_SYNTAX else ("detached" if node == DETACHED else "linked")
        counts[family][name] += 1
        links[digest([family, at, node])] += 1

    for owner, block in ref["instances"].items():
        active, other = data["links"][owner], data["outside"][owner]
        require(len(active) == len(block["sites"]) == len(gaps["rows"][owner]) and
                len(other) == len(gaps["outside"][owner]), "link counts")
        for site, node, row in zip(block["sites"], active, gaps["rows"][owner]):
            require(site == row[:3], "changed slot")
            add(site[0], site[2], node)
        for (kind, role, node), row in zip(other, gaps["outside"][owner]):
            require([kind, role] == row[:2], "changed other")
            if node >= 0:
                require(node < len(data["nodes"]) and data["nodes"][node][0] == row[3], "wrong kind")
            add("outside/"+kind, row[2], node)
    return dict(counts), links


def verify(data: dict, gaps: dict, tree_pin: str, interval_pin: str) -> dict:
    nodes, tokens = data["nodes"], data["tokens"]
    require(data["schema"] == SCHEMA and all(data[k] == data["census"][k] == gaps[k]
            for k in ("configuration_id", "population_sha256")), "wrong scope")
    require(digest([n[2:] for n in nodes]) == interval_pin, "subtree length drift")
    counts, links = associations(data, gaps)
    observed = dict(nodes=len(nodes), tokens=len(tokens), kinds=dict(Counter(n[0] for n in nodes)),
                    traversal=digest(events(nodes, tokens)), linked=sum(links.values()), associations=digest(links))
    require(digest(observed) == tree_pin, "syntax witness drift")
    return counts


def physical(data: dict, gaps: dict, root: Path) -> dict:
    files = data["census"]["files"]
    require([f["name"] for f in gaps["files"]] == files, "file order")
    raw = [source_bytes(root, f, data["census"]["configuration"]["files"][f]) for f in files]
    seen, counts = defaultdict(set), Counter()
    for kind, word, origin, source, expansion in data["tokens"]:
        if origin == "empty":
            require(not word and not source and not expansion, "bad marker")
            continue
        if origin == "file":
            i, offset = source
            require(0 <= i < len(files) and offset >= 0 and word and raw[i].startswith(word.encode(), offset),
                    "wrong physical token")
            seen[i].add(offset)
        else:
            require(origin == "macro" and word, "bad expansion")
            counts["macro_source"] += int(source is not None)
            counts["macro_call"] += int(expansion is not None)
            if source is not None:
                i, offset = source
                counts["macro_spelling"] += int(raw[i].startswith(word.encode(), offset))
    for i, content in enumerate(raw):
        stream, diag = lex(content)
        actual = "".join("1" if p in seen[i] else "0" for p, _, _ in stream.values())
        require(not diag and actual == gaps["files"][i]["syntax_starts"], "raw start mask")
        counts["distinct_file_starts"] += len(seen[i])
    return dict(counts)


def run(reports: Path, root: Path, stem: str, folder: Path) -> dict:
    gap_pin, tree_pin, interval_pin = PINS[stem]
    buf = (folder/"564.json").read_bytes()
    require(sha256(buf).hexdigest() == gap_pin, "H22 drift")
    gaps = json.loads(buf)
    views = load(reports, stem)
    design, _, _, _ = panel(reports, root, stem)
    data = build(design, root)
    require(data["census"] == views["census"], "census drift")
    rebind(design, root, data)
    data["supplement"] = supplement(data, views)
    verify_supplement(data, gaps, views)
    verify_identities(data, views, IMPLICIT[stem])
    data["coverage"] = verify(data, gaps, tree_pin, interval_pin)
    data["physical"] = physical(data, gaps, root)
    return data


if __name__ == "__main__":
    reports, root, stem, folder, target = sys.argv[1:]
    result = run(Path(reports), Path(root).resolve(), stem, Path(folder))
    with Path(target).open("xb") as f:
        f.write(encode(result))
    print(stem, digest(result), result["physical"])
