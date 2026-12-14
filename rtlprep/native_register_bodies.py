"""Reconstruct a restricted register macro body from physical tokens."""
from collections import Counter, defaultdict
from functools import lru_cache

from .completeness_reference import digest
from .native_census import census
from .native_macro_events import arguments
from .native_spans import require, Refused
from .raw_anchors import lex, source_bytes


def substitute(definition, start, call, offset, name, defaults):
    require(definition[start] == "always_ff" and call[offset] == "`"+name, "header")
    header = next((p for p in range(start-1, max(-1, start-2048), -1) if definition[p] == "`define"), None)
    require(header is not None and definition[header+1] == name, "definition")
    formal = arguments(definition, header+2)
    actual = arguments(call, offset+1)
    require(len(actual) <= len(formal), "arity")
    bindings = {}
    for i, part in enumerate(formal):
        require(part and part[0] not in bindings, "parameter")
        if i < len(actual) and actual[i]:
            bindings[part[0]] = actual[i]
        else:
            require(len(part) == 3 and part[1] == "=" and part[2] in defaults, "default")
            bindings[part[0]] = [defaults[part[2]]]
    result = []
    for token in definition[start:]:
        if token != "\\":
            result.extend(bindings.get(token, [token]))
        require(len(result) <= 65536, "expansion_budget")
    require(result[-1] == "end" and not any("`" in t for t in result), "unsupported_expansion")
    return result


def syntax_words(s):
    from pyslang.parsing import Token
    words = []

    def collect(t):
        if isinstance(t, Token):
            require(not t.isMissing and len(words) < 65536, "syntax_budget")
            words.append(t.rawText)

    s.visit(collect)
    return words


def bodies(design, root, ref, writes, processes, macro):
    for report in (writes, processes, macro):
        if any(report[k] != ref[k] for k in ("configuration_id", "population_sha256")):
            raise ValueError("foreign input")
    headers = {(p, r["slot"]): r for p, rows in macro["items"].items() for r in rows if r["status"] == "header"}
    children = defaultdict(list)
    for p, rows in processes["relations"].items():
        for child, parent in rows:
            if (p, parent) in headers:
                children[p, parent].append(child)
    events = {(p, r["slot"]): r for p, rows in macro["items"].items() for r in rows}
    previous = {(p, r["slot"]): r["status"] for p, rows in writes["items"].items() for r in rows}

    @lru_cache(maxsize=12)
    def physical(i):
        name = ref["files"][i]
        raw = source_bytes(root, name, ref["configuration"]["files"][name])
        tokens, diag = lex(raw)
        if diag:
            raise ValueError("lexical diagnostics")
        return [v[2] for v in tokens.values()], {loc: j for j, loc in enumerate(tokens)}, raw.split(b"\n")

    def read(loc):
        words, index, _ = physical(loc[0])
        return words, index[tuple(loc[1:])]

    def expand(header, path, slots):
        defaults = {}
        for slot in slots:
            event = events.get((path, slot))
            if event and event["status"] == "default":
                words, pos = read(event["origin"])
                require(pos >= 2 and words[pos-2] == "`define" and words[pos] == event["signal"], "default_origin")
                defaults["`"+words[pos-1]] = words[pos]
        file, line, _ = header["definition"]
        definition, start = read(header["definition"])
        _, index, lines = physical(file)
        while line < len(lines) and lines[line-1].rstrip().endswith(b"\\"):
            line += 1
        end = next((j for (l, _), j in index.items() if l > line), len(definition))
        call, offset = read(header["call"])
        return substitute(definition[:end], start, call, offset, header["macro"], defaults)

    output, pending = defaultdict(list), {}

    def visit(path, slot, family, node):
        key = path, slot
        if key in headers:
            h = headers[key]
            row = dict(slot=slot, macro=h["macro"], call=h["call"], definition=h["definition"])
            output[path].append(row)
            try:
                require(family == "process" and node.procedureKind.name == "AlwaysFF", "procedure")
                words = expand(h, path, children[key])
                require(words == syntax_words(node.syntax), "expansion_mismatch")
                row.update(status="expanded", tokens=words, assignments=[])
                cursor = [0]
                for child in children[key]:
                    if (path, child) in previous:
                        pending[path, child] = row, cursor
            except Refused as exc:
                row.update(status="refused", reason=str(exc))
        if key in pending:
            row, cursor = pending.pop(key)
            require(family == "assignment" and previous[key] != "matched" and node.isNonBlocking
                    and not node.isCompound and node.timingControl is None, "assignment_form")
            left, right = syntax_words(node.syntax.left), syntax_words(node.syntax.right)
            sequence = left + ["<="] + right
            start = row["tokens"].index("<=", cursor[0]) - len(left)
            end = start+len(sequence)
            require(start >= cursor[0] and row["tokens"][start:end] == sequence, "assignment_tokens")
            cursor[0] = end
            row["assignments"].append(dict(slot=slot, start=start, operator=start+len(left), end=end,
                                           previous=previous[key], tokens_sha256=digest(sequence)))

    if census(design, root, observe=visit) != ref or pending:
        raise ValueError("changed register census")
    return dict(schema="native_register_bodies_v1", configuration_id=ref["configuration_id"],
                population_sha256=ref["population_sha256"], items=dict(output),
                totals=dict(Counter(r["status"] for rows in output.values() for r in rows)))
