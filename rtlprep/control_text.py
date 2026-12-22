"""Authenticated, on-demand control headers for physical writes in a native snapshot."""
from functools import lru_cache
import re

from .native_control import CONTROLS, trace
from .native_ledger import keyed, require
from .native_spans import Refused, require as supported
from .operator_lookup import encode
from .raw_anchors import lex, source_bytes


def nominal(loop, ctx) -> dict | None:
    """Domain of the for header alone, assuming normal progression through the body."""
    from pyslang import SVInt

    def number(expr):
        v = expr.eval(ctx).value
        if isinstance(v, SVInt) and not v.hasUnknown and 0 <= int(v) <= 4096:
            return int(v)
        return None

    test = loop.stopExpr
    if (len(loop.loopVars) != 1 or len(loop.steps) != 1 or loop.initializers
            or test is None or test.kind.name != "BinaryOp"):
        return None
    var, step = loop.loopVars[0], loop.steps[0]
    if (var.initializer is None or not var.type.isIntegral or var.type.bitWidth != 32
            or step.kind.name != "UnaryOp" or test.left.type.bitWidth != 32
            or test.right.type.bitWidth != 32):
        return None
    lhs = test.left
    if lhs.kind.name == "Conversion" and lhs.isImplicit:
        lhs = lhs.operand
    if not all(x.kind.name == "NamedValue" and x.symbol == var for x in (lhs, step.operand)):
        return None
    start, stop = number(var.initializer), number(test.right)
    if start is None or stop is None:
        return None
    if test.op.name == "LessThan" and step.op.name == "Postincrement":
        stride = 1
    elif (test.op.name == "GreaterThanEqual" and step.op.name == "Postdecrement"
          and var.type.isSigned and test.left.type.isSigned and test.right.type.isSigned):
        stride, stop = -1, stop - 1
    else:
        return None
    return dict(variable=var.name, start=start, stop_exclusive=stop, step=stride)


def headers(design, root, ref: dict, delivery: dict, owners: set[str]) -> dict:
    """Cross-check the AST token prefix against the independently lexed source."""
    from pyslang import ast
    from pyslang.parsing import Token
    controls, ctx = {}, None
    budget = 5_000_000

    @lru_cache(maxsize=12)
    def physical(index):
        name = ref["files"][index]
        raw = source_bytes(root, name, ref["configuration"]["files"][name])
        stream, diagnostics = lex(raw)
        require(not diagnostics, "header lexical diagnostics")
        return raw, stream, list(stream), {loc: j for j, loc in enumerate(stream)}

    def segment(syntax, last, locate):
        nonlocal budget
        seen, done = [], False

        def collect(t):
            nonlocal done, budget
            budget -= 1
            require(budget >= 0, "header traversal budget")
            if not done and isinstance(t, Token):
                at = locate(t.location)
                supported(at and not t.isMissing and len(seen) < 4096, "nonphysical_header")
                seen.append((at, t.rawText))
                done = t.location == last.location

        syntax.visit(collect)
        supported(seen and done, "incomplete_header")
        a, b = seen[0][0], seen[-1][0]
        raw, stream, positions, indices = physical(a[0])
        i, j = tuple(a[1:]), tuple(b[1:])
        supported(i in indices and j in indices, "missing_token")
        cursor = indices[i]
        previous = ""
        for at, word in seen:
            supported(cursor < len(positions) and at == [a[0], *positions[cursor]], "changed_header")
            end, _, part = stream[positions[cursor]]
            end += len(part.encode())
            cursor += 1
            if part != word:
                # The standalone lexer can split 7b2 or 110?? following a base.
                # Only allow contiguous fragments of that same based digit token.
                supported(re.fullmatch(r"'[sS]?[hHoOdDbB]", previous)
                          and re.fullmatch(r"[a-fA-F0-9xXzZ?_]+", word), "split_nonliteral")
                while len(part) < len(word):
                    supported(cursor < len(positions), "truncated_literal")
                    offset, _, piece = stream[positions[cursor]]
                    supported(offset == end, "discontinuous_literal")
                    end += len(piece.encode())
                    part += piece
                    cursor += 1
                supported(part == word, "changed_literal")
            previous = word
        start = stream[i][0]
        supported(0 < end-start <= 65536, "header_bytes")
        return dict(span=[a, b], text=raw[start:end].decode(), last=last.rawText)

    def observe(o, s, family, node, locate):
        nonlocal ctx
        if family == "instance":
            ctx = ast.EvalContext(node)
        if family not in CONTROLS and family != "process":
            return
        syntax = node.syntax
        frame = dict(instance=o, slot=s, family=family)
        controls[o, s] = frame
        try:
            supported(syntax is not None, "no_header")
            if family == "process":
                supported(hasattr(syntax, "keyword"), "other_process")
                stmt = syntax.statement
                last = (stmt.timingControl.getLastToken() if stmt.kind.name == "TimingControlStatement"
                        else syntax.keyword)
            else:
                supported(hasattr(syntax, "closeParen"), "other_control")
                last = syntax.closeParen
                if family == "case" and syntax.matchesOrInside.rawText:
                    last = syntax.matchesOrInside
            header = segment(syntax, last, locate)
            labels = {}
            if family == "case":
                n = 0
                for item in syntax.items:
                    if item.kind.name == "DefaultCaseItem":
                        arm = "default"
                    else:
                        supported(item.kind.name == "StandardCaseItem", "other_case")
                        arm = f"item{n}"
                        n += 1
                    end = item.colon if item.colon.rawText else item.defaultKeyword
                    labels[arm] = segment(item, end, locate)
                supported(n == len(node.items) and ("default" in labels) == (node.defaultCase is not None),
                          "case_partition")
            domain = nominal(node, ctx) if node.kind.name == "ForLoop" else None
            frame.update(status="verified", header=header, labels=labels, domain=domain)
        except Refused as exc:
            frame.update(status="unresolved", reason=str(exc))

    result = trace(design, root, ref, delivery, owners, inspect=observe)
    result.update(schema="control_headers_v1", frames=list(controls.values()), files=ref["files"])
    return result


def view(report: dict, owner: str, slots: list[int]) -> dict:
    """Select by instance and slot. Missing text keeps an explicit partial status."""
    require(report["schema"] == "control_headers_v1" and slots and len(slots) <= 500000
            and all(type(s) is int and s >= 0 for s in slots)
            and len(slots) == len(set(slots)), "selection")
    rows, frames = keyed(report["items"]), keyed(report["frames"])
    procs = keyed(report["processes"])
    selected, selected_files, paths = {}, {}, []
    for s in slots:
        require((owner, s) in rows, "unknown assignment")
        w = rows[owner, s]
        if w["status"] != "path":
            paths.append([s, w["status"], w.get("reason")])
            continue
        p = procs[owner, w["process"]]
        links = [[p["slot"], "process", p["at"]]]
        links.extend([x["slot"], x["arm"], x["at"]] for x in w["path"])
        complete = True
        for key, arm, at in links:
            frame = frames[owner, key]
            if frame["status"] != "verified":
                complete = False
            else:
                family = frame["family"]
                valid = {"conditional": ("then", "else"), "process": ("process",),
                         "case": frame["labels"], "procedural_loop": ("for",)}
                require(arm in valid[family] and at == frame["header"]["span"][0], "wrong header")
                for piece in [frame["header"], *frame["labels"].values()]:
                    file = piece["span"][0][0]
                    selected_files[str(file)] = report["files"][file]
            selected[key] = frame
        paths.append([s, "path" if complete else "partial", [[k, a] for k, a, _ in links]])
    return dict(instance=owner, configuration_id=report["configuration_id"],
                population_sha256=report["population_sha256"], files=selected_files,
                frames=list(selected.values()), paths=paths)


def render(result: dict) -> str:
    """Supplement to a snapshot. Labels stay in source order, including default."""
    lines = ["Contrôles syntaxiques, de l’extérieur vers l’intérieur. Aucun chemin garanti actif.",
             "Repères fichier:ligne:colonne du premier token. Domaine nominal [début,fin exclue,pas].",
             "INSTANCE " + result["instance"], "FICHIERS " + encode(result["files"]).decode()]

    def show(piece):
        return ":".join(map(str, piece["span"][0])) + " " + encode(piece["text"]).decode()

    for frame in result["frames"]:
        line = f'#{frame["slot"]} '
        if frame["status"] != "verified":
            lines.append(line + "? " + frame["reason"])
            continue
        line += show(frame["header"])
        if frame["family"] == "procedural_loop":
            d = frame["domain"]
            line += f' {d["variable"]}=[{d["start"]},{d["stop_exclusive"]},{d["step"]}]' if d else " ?"
        for arm, piece in sorted(frame["labels"].items(), key=lambda entry: entry[1]["span"]):
            line += " " + arm + " " + show(piece)
        lines.append(line)
    lines.append("Écriture, statut, contrôles [numéro,branche] ou motif")
    lines.extend(encode(r).decode() for r in result["paths"])
    return "\n".join(lines)
