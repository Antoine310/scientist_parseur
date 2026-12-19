"""Audit the fields actually stored in native_delivery_v1, independently of its builder."""
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

from .completeness_reference import digest
from .native_baseline import indexed
from .native_census import census
from .native_ledger import keyed, require
from .native_register_bodies import syntax_words
from .raw_anchors import lex, source_bytes

CONTROL = ("if", "else", "case", "casez", "casex", "for", "?")
KEYS = {"instance", "slot", "family", "status"}


def source_reader(root: Path, ref: dict):
    @lru_cache(maxsize=24)
    def read(idx):
        require(type(idx) is int and 0 <= idx < len(ref["files"]), "file index")
        name = ref["files"][idx]
        raw = source_bytes(root, name, ref["configuration"]["files"][name])
        tokens, diag = lex(raw)
        require(not diag, "lexer diagnostics")
        return [v[2] for v in tokens.values()], {loc: i for i, loc in enumerate(tokens)}
    return read


def interval(read, span: list) -> tuple[list, int, int]:
    first, last = span
    require(first[0] == last[0] and first <= last, "invalid interval")
    words, index = read(first[0])
    a, b = tuple(first[1:]), tuple(last[1:])
    require(a in index and b in index, "missing boundary")
    return words, index[a], index[b]+1


def compare_write(row: dict, lhs: list, operator: str, rhs: list) -> None:
    fields = {"span"} if row["status"] == "physical" else {"call", "definition", "process"}
    require(row.keys() == KEYS | fields | {"lhs", "operator", "rhs"} and lhs and rhs
            and (row["lhs"], row["operator"], row["rhs"]) == (lhs, operator, rhs),
            "assignment field mismatch")


def compare_member(row: dict, node, locate, manager, read) -> None:
    def word(at):
        tokens, a, _ = interval(read, [at, at])
        return tokens[a]

    symbol = node.member
    loc = symbol.location
    macro = manager.isMacroLoc(loc)
    require(row.keys() == KEYS | {"name", "use", "declaration"} | ({"call", "macro"} if macro else set())
            and row["status"] == ("macro_field" if macro else "field"), "member fields")
    if macro:
        require(locate(manager.getFullyExpandedLoc(loc)) == row["call"]
                and word(row["call"]) == "`"+row["macro"], "member macro origin")
    require(row["declaration"] == locate(manager.getFullyOriginalLoc(loc))
            and symbol.name == row["name"] == word(row["use"]) == word(row["declaration"]),
            "member name or declaration")
    use = row["use"]
    end = locate(node.sourceRange.end)
    require(end == [use[0], use[1], use[2]+len(symbol.name.encode())], "member use")


def inspect(design, root: Path, ref: dict, views: dict) -> dict:
    read = source_reader(root, ref)
    rows = keyed(views["delivery"]["items"])
    prior = indexed(views["writes"])
    processes = indexed(views["processes"])
    macros = indexed(views["bodies"])
    seen, seen_processes = set(), set()
    kinds, pending, parents = {}, {}, {}

    def visit(o, s, family, node, locate, manager):
        key = o, s
        if family == "process":
            kinds[key] = node.procedureKind.name
            require(key in processes and processes[key].get("procedure", kinds[key]) == kinds[key],
                    "process kind")
            seen_processes.add(key)

            def owner(child):
                if child.kind.name == "Assignment":
                    require((o, child) not in pending, "duplicate writer")
                    pending[o, child] = s

            node.body.visit(owner)
            return
        if family not in ("assignment", "member_access"):
            return
        require(key in rows and key not in seen and rows[key]["family"] == family, "delivery key")
        seen.add(key)
        row = rows[key]
        if family == "member_access":
            compare_member(row, node, locate, manager, read)
            return
        parent = parents[key] = pending.pop((o, node), None)
        status = row["status"]
        if status == "refused":
            require(row.keys() == KEYS | {"reason"} and row["reason"] == prior[key]["status"] != "matched",
                    "changed refusal")
            return

        syntax = node.syntax
        while syntax is not None and syntax.kind.name == "ParenthesizedExpression":
            syntax = syntax.expression
        require(syntax is not None and not node.isCompound and node.timingControl is None,
                "assignment form")
        # No splitting at a token inferred from an archived RHS.
        operator = syntax.operatorToken.rawText
        require(operator == ("<=" if node.isNonBlocking else "="), "assignment operator")
        compare_write(row, syntax_words(syntax.left), operator, syntax_words(syntax.right))
        if status == "physical":
            boundaries = [locate(syntax.getFirstToken().location), locate(syntax.getLastToken().location)]
            require(prior[key]["status"] == "matched" and boundaries == row["span"] == prior[key]["span"],
                    "assignment origin")
            words, start, stop = interval(read, boundaries)
            require(words[start:stop] == row["lhs"]+[operator]+row["rhs"], "source disagreement")
        else:
            require(status == "expanded" and parent is not None and parent == row["process"]
                    and prior[key]["status"] != "matched", "expansion parent")
            body = macros[o, parent]
            require(body["status"] == "expanded" and row["call"] == body["call"]
                    and row["definition"] == body["definition"]
                    and sum(item["slot"] == s for item in body["assignments"]) == 1, "expansion origin")

    require(census(design, root, observe_source=visit) == ref, "native drift")
    require(seen == rows.keys() and parents.keys() == prior.keys() and not pending, "delivery omissions")
    require(seen_processes == {k for k in processes if ref["instances"][k[0]]["sites"][k[1]][0] == "process"},
            "process omissions")
    published = {}
    for o, links in views["processes"]["relations"].items():
        for s, parent in links:
            if (o, s) in prior:
                require((o, s) not in published, "duplicate relationship")
                published[o, s] = parent
    require(parents == published, "changed process relationships")
    children = defaultdict(list)
    for (o, slot), parent in parents.items():
        if parent is not None:
            children[o, parent].append(slot)
    return dict(kinds=kinds, children=children, rows=rows, processes=processes, read=read)


def projection(process: dict, writes: list, read) -> dict:
    """Compare token positions within one instance. Exclude separators outside the writes."""
    words, first, stop = interval(read, process["span"])
    block = words[first:stop]
    require(digest(block) == process["tokens_sha256"] and len(block) == process["tokens"],
            "process content")
    included = set()
    for row in writes:
        if row["status"] == "refused":
            continue
        require(row["status"] == "physical" and row["span"][0][0] == process["span"][0][0],
                "nonphysical child")
        _, a, b = interval(read, row["span"])
        require(first <= a < b <= stop and words[a:b] == row["lhs"]+[row["operator"]]+row["rhs"],
                "foreign write")
        included.update(range(a-first, b-first))
    control = Counter(word for word in block if word in CONTROL)
    direct = Counter(block[i] for i in included if block[i] in CONTROL)
    return dict(tokens=len(block), in_writes=len(included), positions_sha256=digest(sorted(included)),
                control=dict(control), in_writes_control=dict(direct))
