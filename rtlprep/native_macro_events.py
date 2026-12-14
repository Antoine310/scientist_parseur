"""Partial provenance for macro headers and explicit assertion syntax."""
from collections import Counter, defaultdict
from functools import lru_cache

from .native_spans import project, require, Refused
from .raw_anchors import lex, source_bytes


def arguments(tokens, start):
    require(tokens[start:start+1] == ["("], "missing_arguments")
    stack, args = [], [[]]
    pairs = {"(": ")", "[": "]", "{": "}"}
    for t in tokens[start+1:start+4097]:
        if not stack and t == ")":
            return args
        if not stack and t == ",":
            args.append([])
            continue
        if t in pairs:
            stack.append(pairs[t])
        elif t in pairs.values():
            require(stack and stack.pop() == t, "unbalanced")
        args[-1].append(t)
    raise Refused("arguments_budget")


def verify_macro(row, read):
    name = row["macro"]
    call, i = read(row["call"])
    definition, j = read(row["definition"])
    require(call[i] == "`"+name and definition[j] == row["word"], "macro_token")
    header = next((p for p in range(j-1, max(-1, j-2048), -1) if definition[p] == "`define"), None)
    require(header is not None and definition[header+1] == name, "macro_header")
    if row["word"] == "always_ff":
        return "header"
    require(row["word"] in ("posedge", "negedge"), "edge")
    require(definition[j+1:j+2] == ["("] and definition[j+3:j+4] == [")"], "edge_shape")
    formal = definition[j+2]
    params = arguments(definition, header+2)
    positions = [pos for pos, part in enumerate(params) if part[:1] == [formal]]
    require(len(positions) == 1, "formal")
    pos = positions[0]
    actual = arguments(call, i+1)
    require(len(actual) <= len(params), "arity")
    for key in ("origin", "declaration"):
        tokens, at = read(row[key])
        require(tokens[at] == row["signal"], "signal_token")
    if pos < len(actual) and actual[pos]:
        require(actual[pos] == [row["signal"]] and row["origin"][0] == row["call"][0], "actual")
        _, origin = read(row["origin"])
        require(origin == i+2+sum(len(v)+1 for v in actual[:pos]), "actual_position")
        return "explicit"
    param = params[pos]
    require(len(param) == 3 and param[1] == "=" and param[2].startswith("`"), "default_shape")
    tokens, at = read(row["origin"])
    require(at >= 2 and tokens[at-2:at] == ["`define", param[2][1:]], "default_token")
    return "default"


def assertion(family, node, syntax, locate):
    require(syntax.kind.name == "ConcurrentAssertionMember", "not_assertion")
    return dict(statement=syntax.statement.kind.name)


def recover(design, root, ref, previous):
    from pyslang import ast
    for path, block in ref["instances"].items():
        if [r["slot"] for r in previous["items"].get(path, [])] != [
                i for i, site in enumerate(block["sites"]) if site[0] in ("process", "signal_event", "implicit_event")]:
            raise ValueError("changed process population")
    pending = {(p, r["slot"]): r["status"] for p, rows in previous["items"].items()
               for r in rows if r["status"] != "matched"}
    macros = defaultdict(list)

    @lru_cache(maxsize=12)
    def physical(i):
        name = ref["files"][i]
        tokens, diag = lex(source_bytes(root, name, ref["configuration"]["files"][name]))
        if diag:
            raise ValueError("lexical diagnostics")
        return [v[2] for v in tokens.values()], {loc: j for j, loc in enumerate(tokens)}

    def read(loc):
        require(loc, "missing_location")
        tokens, indices = physical(loc[0])
        key = tuple(loc[1:])
        require(key in indices, "missing_token")
        return tokens, indices[key]

    def observe(path, slot, family, node, locate, manager):
        if (path, slot) not in pending or family not in ("process", "signal_event"):
            return
        syntax = node.syntax
        if syntax is None or manager.isFileLoc(syntax.getFirstToken().location):
            return
        row = dict(slot=slot)
        macros[path].append(row)
        try:
            if family == "process":
                require(node.procedureKind.name == "AlwaysFF", "procedure")
                token, word = syntax.getFirstToken(), "always_ff"
            else:
                event = syntax.expr if syntax.kind.name == "EventControlWithExpression" else syntax
                while event.kind.name == "ParenthesizedEventExpression":
                    event = event.expr
                require(event.kind.name == "SignalEventExpression" and node.iffCondition is None and
                        isinstance(node.expr, ast.NamedValueExpression), "complex_event")
                token = event.edge
                word = {"PosEdge": "posedge", "NegEdge": "negedge"}.get(node.edge.name)
                row.update(signal=node.expr.symbol.name, declaration=locate(node.expr.symbol.location),
                           origin=locate(manager.getFullyOriginalLoc(node.expr.sourceRange.start)))
            loc = token.location
            require(word and word == token.rawText and manager.isMacroLoc(loc), "word")
            row.update(word=word, macro=manager.getMacroName(loc),
                       call=locate(manager.getFullyExpandedLoc(loc)),
                       definition=locate(manager.getFullyOriginalLoc(loc)))
            row["status"] = verify_macro(row, read)
        except Refused as exc:
            row.update(status="refused", reason=str(exc))

    result = project(design, root, ref, ("process",), assertion, "native_temporal_residual_v1",
                     observe_source=observe)
    if any(previous[k] != ref[k] for k in ("configuration_id", "population_sha256")):
        raise ValueError("foreign process report")
    output = defaultdict(list)
    for path, rows in result["items"].items():
        for r in rows:
            if (path, r["slot"]) in pending and r["status"] != "not_assertion":
                output[path].append(r)
    for path, rows in macros.items():
        output[path].extend(rows)
    for path, rows in output.items():
        for r in rows:
            r["previous"] = pending.pop((path, r["slot"]))
    for (path, slot), status in pending.items():
        output[path].append(dict(slot=slot, previous=status, status="unresolved"))
    result["items"] = {p: sorted(rows, key=lambda r: r["slot"]) for p, rows in output.items()}
    result["totals"] = dict(Counter(r["status"] for rows in output.values() for r in rows))
    return result
