"""H29 witness. Start with physical files, not selected H28 blocks or answers."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from rtlprep.completeness_reference import digest
from rtlprep.native_ledger import require
from rtlprep.native_register_bodies import syntax_words
from scripts.h20_trials import BODIES, source
from scripts.h23_oracle import ascend
from scripts.h28_chains import FILES, TAGS
from scripts.h28_contexts import CATALOGUES, read
from scripts.h28_questions import ORDER
from scripts.h28a_ledger import MANIFEST


# Contract for these public sources only. All other physical blocks have
# an earlier H27 witness. Never pass these bounds to the file renderer.
UNPAIRED = {"core/ex_stage.sv": [(332, 338)]}
PILOT_END = {"mux": 10, "order": 8, "state": 8, "wild": 9}


def inputs(cv32: Path, cva6: Path) -> dict:
    packages = {}
    for family in BODIES:
        for flip in range(2):
            name = family+str(flip)
            packages[name] = {"": (name+".sv", source(family, flip).encode())}
    for path in ORDER:
        packages[path] = {"": (path, (cva6/path).read_bytes())}
    for group, stem, root in (("lsu", "cv32e40p", cv32), ("sram", "cva6-rv64", cva6)):
        packages[group] = {tag: (FILES[tag], (root/FILES[tag]).read_bytes()) for tag in TAGS[stem]}
    return packages


def group(name: str) -> str:
    return name[:-1] if name.startswith(("lsu", "sram")) else name


def original(root: Path, packages: dict) -> dict:
    """Bind all source bytes (LF, final LF included) to H28a's actual A messages."""
    cases = json.loads(read(root/"manifest.json", MANIFEST))["cases"]
    require(len(cases) == 17 and {group(k) for k in cases} == packages.keys(), "file set")
    result = {}
    for key, case in cases.items():
        pin = case["arms"]["A"]["sha256"]
        raw = read(root/"messages"/(pin+".txt"), pin)
        head, sep, body = raw.partition(b"\n\n")
        require(sep and sha256(head+sep).hexdigest() == case["instruction"], "instructions")
        expected = bytearray()
        for tag, (name, data) in packages[group(key)].items():
            if tag:
                expected.extend(f"\n{tag} {name}\n".encode())
            prefix = tag+":" if tag else "L"
            require(data.endswith(b"\n") and b"\r" not in data, "source framing")
            for number, line in enumerate(data.split(b"\n")[:-1], 1):
                expected.extend(f"{prefix}{number} ".encode()+line+b"\n")
        require(body == expected, "source differs from H28a")
        result[key] = (case["panel"], head+sep, raw)
    return result


def upward(raw: bytes, start: int, end: int) -> list:
    """A second traversal from assignments to ancestors using H23's independent oracle."""
    from pyslang import SourceManager, syntax

    text = raw.decode().splitlines()[start-1:end]
    require(len(text) == end-start+1 and all("`" not in line for line in text), "witness span")
    manager = SourceManager()
    tree = syntax.SyntaxTree.fromText("module witness;\n"+"\n".join(text)+"\nendmodule", manager)
    require(not len(tree.diagnostics), "witness syntax")
    cache, rows, origins = {}, [], []

    def locate(location):
        return [manager.getLineNumber(location)+start-2, manager.getColumnNumber(location)]

    def collect(node):
        kind = node.kind.name
        if kind == "AlwaysCombBlock":
            origins.append(locate(node.keyword.location))
        if kind.endswith("AssignmentExpression"):
            at, path = ascend(node, locate, cache)
            require(at[0] == start and node.operatorToken.rawText.endswith("="), "witness operator")
            rows.append([locate(node.operatorToken.location), syntax_words(node.left),
                         node.operatorToken.rawText, syntax_words(node.right), path])

    tree.root.visit(collect)
    require(len(origins) == 1 and origins[0][0] == start and rows, "witness population")
    return sorted(rows)


def prior(catalogues: Path, scope: set) -> tuple[dict, Counter, list]:
    """Keep distinct instance identities even when a spelling can be shared."""
    physical, observations, identities = {}, Counter(), []
    for stem, code in (("cv32e40p", "C"), ("cva6-rv64", "R")):
        raw = read(catalogues/(code+".catalogue"), CATALOGUES[stem])
        for record in json.loads(raw):
            m = record["meta"]
            if m["file"] not in scope:
                continue
            (idx, first, _), (j, last, _) = m["span"]
            require(idx == j and m["scope"] == "syntax_only_not_execution", "catalogue span")
            key = m["file"], first, last
            seen = []
            for slot, pos, lhs, op, rhs, path, actions in record["writes"]:
                require(pos[0] == idx and not actions and all(p[0] == idx for p, *_ in path),
                        "foreign coordinate or side action")
                trail = [[p[1:], role, digest([header, labels])] for p, role, header, labels in path]
                seen.append([pos[1:], lhs, op, rhs, trail])
                identities.append([m["configuration"], m["instance"], m["process"], slot, *key, pos])
            require(physical.setdefault(key, sorted(seen)) == sorted(seen), "divergent spellings")
            observations.update({"instances": 1, "writes": len(seen),
                                 "refused": int(m["H26"][0] == "refused")})
    require(len({tuple(k[:4]) for k in identities}) == len(identities), "repeated event")
    return physical, observations, identities


def oracle(packages: dict, catalogues: Path) -> tuple[dict, dict]:
    files = [entry for group_files in packages.values() for entry in group_files.values()]
    require(len(files) == len(dict(files)) == 16, "source denominator")
    physical, counts, identities = prior(catalogues, set(dict(files)))
    result = {}
    for name, raw in files:
        spans = [(a, b) for f, a, b in physical if f == name]
        spans.extend(UNPAIRED.get(name, []))
        if name[:-4] in PILOT_END:
            last = PILOT_END[name[:-4]]
            spans.extend([(4, last), (last+1, last+3)])
        blocks = {}
        for a, b in sorted(spans):
            entries = upward(raw, a, b)
            require(a not in blocks and physical.get((name, a, b), entries) == entries, "H27 discrepancy")
            blocks[a] = entries
        result[name] = blocks
    sizes = [len(row) for f in result.values() for row in f.values()]
    return result, dict(physical_blocks=len(sizes), physical_writes=sum(sizes),
                        h27=dict(counts, distinct_blocks=len(physical), sites_sha256=digest(identities)),
                        oracle_sha256=digest(result))


def reference(packages: dict, catalogues: Path) -> dict:
    blocks, check = oracle(packages, catalogues)
    require(check == dict(
        physical_blocks=42, physical_writes=179,
        h27=dict(instances=77, writes=387, refused=30, distinct_blocks=25,
                 sites_sha256="4ab7e6d1083cab191a5d0c4951a39563278ccd748f63dbe12988b778e2abeb08"),
        oracle_sha256="b6c10c68498cc614b06b2481f05aa0cc13fa8991bdffd8ba9ec6da5edf719057"),
        "reference population or identity")
    return blocks
