"""Recover field tokens from exclusive member ends, without textual name search."""
from collections import Counter, defaultdict
from functools import lru_cache

from .native_identifiers import identifiers
from .native_spans import require, Refused
from .raw_anchors import lex, source_bytes


def member_at(tokens, end, name):
    file, line, col = end
    start = line, col-len(name.encode())
    words, index = tokens
    j = index.get(start)
    require(j is not None and j > 0 and words[j][1] == name, "member_end")
    dot, text = words[j-1]
    require(text == ".", "separator")
    return [file, *start], [file, *dot]


def recover(design, root, ref, prior):
    from pyslang import ast
    pending = {(path, r["slot"]): r["status"] for path, group in prior["items"].items() for r in group
               if r["status"] != "matched" and ref["instances"][path]["sites"][r["slot"]][0] == "member_access"}
    items = defaultdict(list)

    @lru_cache(maxsize=16)
    def physical(i):
        name = ref["files"][i]
        tokens, diag = lex(source_bytes(root, name, ref["configuration"]["files"][name]))
        if diag:
            raise ValueError("lexical diagnostics")
        return [(loc, t[2]) for loc, t in tokens.items()], {loc: j for j, loc in enumerate(tokens)}

    def token(loc):
        require(loc, "missing_location")
        words, index = physical(loc[0])
        key = tuple(loc[1:])
        require(key in index, "missing_token")
        return words[index[key]][1]

    def visit(path, slot, family, node, locate, manager):
        if (path, slot) not in pending:
            return
        row = dict(slot=slot, previous=pending.pop((path, slot)))
        items[path].append(row)
        try:
            member = node.member
            base = node.value.type.canonicalType
            require(isinstance(member, ast.FieldSymbol) and base.isScope and member in list(base), "foreign_field")
            end = locate(node.sourceRange.end)
            require(end, "nonphysical_end")
            use, dot = member_at(physical(end[0]), end, member.name)
            decl = locate(manager.getFullyOriginalLoc(member.location))
            require(token(decl) == member.name, "declaration")
            if manager.isMacroLoc(member.location):
                call = locate(manager.getFullyExpandedLoc(member.location))
                word = token(call)
                require(word.startswith("`"), "macro_call")
                row.update(call=call, macro=word[1:])
            row.update(status="macro" if "call" in row else "direct", use=use, dot=dot,
                       name=member.name, declaration=decl, end=end)
        except Refused as exc:
            row.update(status="refused", reason=str(exc))

    if identifiers(design, root, ref, observe_source=visit) != prior or pending:
        raise ValueError("changed member reference")
    return dict(schema="native_member_origin_v1", configuration_id=ref["configuration_id"],
                population_sha256=ref["population_sha256"], items=dict(items),
                totals=dict(Counter(r["status"] for rows in items.values() for r in rows)))
