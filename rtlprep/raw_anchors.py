"""Crosswalk from native sites to physical token starts before preprocessing."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from .completeness_reference import digest
from .native_ledger import require


def source_bytes(root, name, checksum):
    root = Path(root).resolve()
    path = (root / name).resolve()
    require(path.is_relative_to(root) and path.stat().st_size <= 16*1024*1024, "raw source path or size")
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == checksum, "changed raw source")
    return raw


def lex(raw):
    from pyslang import BumpAllocator, Diagnostics, SourceManager, parsing
    manager, allocator, diagnostics = SourceManager(), BumpAllocator(), Diagnostics()
    buf = manager.assignText(raw.decode("utf-8"))
    lexer = parsing.Lexer(buf, allocator, diagnostics, manager)
    tokens = {}
    end = 0
    while True:
        t = lexer.lex()
        if t.kind.name == "EndOfFile":
            break
        pos, text = t.location.offset, t.rawText.encode()
        require(pos >= end and text and raw.startswith(text, pos), "invalid raw token")
        end = pos+len(text)
        key = manager.getLineNumber(t.location), manager.getColumnNumber(t.location)
        require(key not in tokens and len(tokens) < 1000000, "raw token collision or budget")
        tokens[key] = (pos, t.kind.name, t.rawText)
    return tokens, len(diagnostics)


def crosswalk(root, census):
    config = census["configuration"]
    require(digest(config) == census["configuration_id"] and sorted(config["files"]) == census["files"]
            and digest(census["instances"]) == census["population_sha256"], "changed reference")
    by_file = defaultdict(list)
    families = defaultdict(Counter)
    for path, block in census["instances"].items():
        for i, (family, _, loc) in enumerate(block["sites"]):
            if loc is None:
                families[family]["unanchored"] += 1
            else:
                file, line, col = loc
                require(0 <= file < len(census["files"]), "file index")
                by_file[file].append((path, i, family, (line, col)))
    files = []
    for file, name in enumerate(census["files"]):
        raw = source_bytes(root, name, config["files"][name])
        tokens, diagnostics = lex(raw)
        sites = by_file[file]
        counts = Counter(loc for _, _, _, loc in sites if loc in tokens)
        local = Counter((path, family, loc) for path, _, family, loc in sites)
        for path, _, family, loc in sites:
            status = ("not_token_start" if loc not in tokens else
                      "unique_in_instance_family" if local[path, family, loc] == 1 else "collision")
            families[family][status] += 1
        files.append(dict(tokens=len(tokens), diagnostics=diagnostics, pointed=len(counts),
                          shared=sum(n > 1 for n in counts.values()),
                          tokens_sha256=digest(list(tokens.items())), hits_sha256=digest(sorted(counts.items()))))
    require({k: sum(c.values()) for k, c in families.items()} == census["families"], "site counts")
    return dict(schema="native_raw_anchors_v1", configuration_id=census["configuration_id"],
                population_sha256=census["population_sha256"], families=dict(families), files=files,
                totals={k: sum(f[k] for f in files) for k in ("tokens", "diagnostics", "pointed", "shared")})
