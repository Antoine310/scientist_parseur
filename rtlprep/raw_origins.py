"""Locate unpaired raw token starts without treating directives as active syntax."""
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path

from .completeness_reference import digest
from .native_census import census
from .native_ledger import require
from .raw_anchors import lex, source_bytes


def directive_ranges(trees, manager, root: Path, files: list) -> tuple:
    """Collect physical half-open spans including the text held by a directive."""
    from pyslang.parsing import Token, TriviaKind
    indexes = {name: i for i, name in enumerate(files)}
    spans, indirect = defaultdict(set), []

    def address(loc):
        if not manager.isFileLoc(loc):
            return None
        name = Path(manager.getFullPath(loc.buffer)).resolve().relative_to(root).as_posix()
        return [indexes[name], loc.offset]

    budget = 5_000_000
    for tree in trees:
        stack = [tree.root]
        while stack:
            budget -= 1
            require(budget >= 0, "preprocessor traversal limit")
            part = stack.pop()
            if not isinstance(part, Token):
                stack.extend(reversed(list(part)))
                continue
            for item in part.trivia:
                if item.kind != TriviaKind.Directive:
                    continue
                node = item.syntax()
                start = node.getFirstToken().location
                end = node.getLastToken().range.end
                if start.buffer != end.buffer or not manager.isFileLoc(start):
                    indirect.append([node.kind.name, address(manager.getFullyOriginalLoc(start)),
                                     address(manager.getFullyExpandedLoc(start))])
                    continue
                path = Path(manager.getFullPath(start.buffer)).resolve()
                name = path.relative_to(root).as_posix()
                require(name in indexes and start.offset <= end.offset, "directive origin")
                spans[indexes[name]].add((node.kind.name, start.offset, end.offset))
    return spans, indirect


def _attach(rows: list, spans: set, column: int, size: int, budget: int) -> int:
    """Retain every containing interval, including overlaps from repeated includes."""
    starts = [row[1] for row in rows]
    for kind, lo, hi in sorted(spans):
        require(0 <= lo <= hi <= size, "range outside source")
        first = bisect_left(starts, lo + int(column == 6))  # strict interior for a token
        last = bisect_left(starts, hi)
        budget -= max(0, last-first)
        require(budget >= 0, "physical overlap limit")
        for i in range(first, last):
            rows[i][column].append([kind, lo, hi])
    return budget


def collect(design, root: Path, inventory: dict, gaps: dict, syntax: dict) -> dict:
    ref = syntax["census"]
    files = ref["files"]
    for field in ("configuration_id", "population_sha256"):
        require(all(artifact[field] == ref[field] for artifact in (inventory, gaps, syntax)),
                "foreign population")
    require(digest(ref["configuration"]) == ref["configuration_id"] and
            digest(ref["instances"]) == ref["population_sha256"], "changed census")
    require(sorted(ref["configuration"]["files"]) == files and
            len(files) == len(inventory["files"]) == len(gaps["files"]), "file population")
    directives, indirect = {}, []

    def observe(trees, manager, names):
        nonlocal directives, indirect
        require(names == files, "foreign files")
        directives, indirect = directive_ranges(trees, manager, root, names)

    fresh = census(design, root, observe_trees=observe)
    require(fresh["configuration_id"] == ref["configuration_id"] and
            fresh["population_sha256"] == ref["population_sha256"], "changed elaboration")
    spans, spelling, call = defaultdict(set), set(), set()
    for kind, text, origin, addr, expansion in syntax["tokens"]:
        if origin == "macro":
            if addr is not None:
                spelling.add(tuple(addr))
            if expansion is not None:
                call.add(tuple(expansion))
        elif origin == "file":
            f, pos = addr
            require(0 <= f < len(files) and text, "token origin")
            spans[f].add((kind, pos, pos+len(text.encode())))
        else:
            require(origin == "empty" and not text, "unknown origin")

    rows, budget = [], 4_000_000
    for i, name in enumerate(files):
        old, gap = inventory["files"][i], gaps["files"][i]
        require(old["name"] == gap["name"] == name, "file order")
        raw = source_bytes(root, name, ref["configuration"]["files"][name])
        stream, diag = lex(raw)
        mask, flags = old["mask"], gap["syntax_starts"]
        require(not diag and set(mask) <= set("01234567") and len(stream) == len(mask) == len(flags) == old["tokens"]
                and digest(list(map(int, mask))) == old["mask_sha256"], "physical inventory")
        direct = {p for _, p, _ in spans[i]}
        selected, counts = [], Counter()
        for ((line, col), (p, kind, text)), m, flag in zip(stream.items(), mask, flags):
            require(flag == str(int(p in direct)), "altered H22 start")
            counts[m+flag] += 1
            if m+flag == "00":
                selected.append([i, p, line, col, kind, text, [], (i, p) in spelling, (i, p) in call, []])
        require(dict(counts) == gap["counts"], "physical partition")
        budget = _attach(selected, spans[i], 6, len(raw), budget)
        budget = _attach(selected, directives[i], 9, len(raw), budget)
        rows.extend(selected)
    return dict(schema="raw_origins_v1", configuration_id=ref["configuration_id"],
                population_sha256=ref["population_sha256"], files=files,
                columns=["file", "offset", "line", "column", "kind", "raw_text", "interior",
                         "macro_origin", "macro_call", "directives"],
                indirect_directives=indirect, rows=rows, counts=summary(rows))


def summary(rows: list) -> dict:
    counts = Counter()
    for _, pos, _, _, _, text, inside, origin, call, directives in rows:
        counts["total"] += 1
        counts["interior"] += bool(inside)
        counts["directive"] += bool(directives)
        counts["macro_origin"] += origin
        counts["macro_call"] += call
        counts["no_witness"] += not (inside or origin or call or directives)
        counts["contained"] += any(lo <= pos and pos+len(text.encode()) <= hi
                                   for _, lo, hi in inside+directives)
    return dict(counts)
