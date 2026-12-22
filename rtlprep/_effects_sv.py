"""SV token and control tree codec adapted from the supplied RTLPrep prototype."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
import re

import pyslang
from pyslang import ast, parsing, syntax as syn

VERSION = "effects-v2"
MAX_VISITS = 2_000_000
MAX_TOKENS = 250_000
MAX_BYTES = 16 * 1024 * 1024
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_$]*\Z")
FRAME = "\nEFFECTS\n"
LEADER = "module __rtlprep_body;\n"
TRAILER = "\nendmodule\n"


def require(ok: object, reason: str) -> None:
    if not ok:
        raise ValueError(reason)


@dataclass(frozen=True)
class Word:
    text: str
    kind: str = ""
    pos: int = -1


def tokens(node: syn.SyntaxNode, manager=None, buf=None) -> list[Word]:
    out = []

    def take(t):
        if not isinstance(t, parsing.Token) or not t.rawText:
            return
        if manager is not None:
            require(manager.isFileLoc(t.location) and t.location.buffer == buf,
                    "expanded macro or inclusion inside target module")
        require(len(out) < MAX_TOKENS, "module token limit")
        require(not t.rawText.startswith("\\") and "\n" not in t.rawText and
                "\r" not in t.rawText, "escaped identifier or multiline literal")
        out.append(Word(t.rawText, t.kind.name, t.location.offset))

    node.visit(take)
    return out


def bounds(n) -> tuple[int, int]:
    return n.sourceRange.start.offset, n.sourceRange.end.offset


def join(words: list[Word]) -> str:
    """Whitespace is insignificant only between separate lexical units."""
    out, prev, kind = [], "", ""
    for w in words:
        cur = w.text
        if not cur:
            continue
        if prev and kind != "IntegerBase":
            a, b = prev[-1], cur[0]
            if (prev in ("always", "always_ff", "always_comb", "always_latch", "initial")
                    or cur == "begin" or (a in ")]" and (b.isalpha() or b in "_$"))
                    or (a.isalnum() or a in "_$") and (b.isalnum() or b in "_$") or
                    (kind == "IntegerLiteral" and b == "?") or
                    (kind != "IntegerLiteral" and a in "+-*/%|&^!~<>:=?#" and b in "+-*/%|&^!~<>:=?#@") or
                    (a == "(" and b == "*") or (a == "*" and b == ")")):
                out.append(" ")
        out.append(cur)
        prev, kind = cur, w.kind
    return "".join(out)


def reparse(body: str):
    """Parse only syntax, without elaborating any external names."""
    tree = syn.SyntaxTree.fromText(LEADER + body + TRAILER)
    require(not any(d.isError() for d in tree.diagnostics), "cannot reparse module body")
    n = tree.root
    require(isinstance(n, syn.ModuleDeclarationSyntax), "unexpected module boundary")
    return tree, n, tokens(n)[3:-1]


def truth(e) -> bool | None:
    cv = e.constant
    if cv is None or not isinstance(cv.value, pyslang.SVInt) or cv.value.hasUnknown:
        return None
    # Slang may know the value despite side effects. Keep these conditions.
    pure = True

    def check(n):
        nonlocal pure
        if (isinstance(n, (ast.CallExpression, ast.AssignmentExpression)) or
                isinstance(n, ast.UnaryExpression) and n.op.name.endswith(("increment", "decrement"))):
            pure = False
    e.visit(check)
    return bool(int(cv.value)) if pure else None


def ordinary_if(n) -> bool:
    if not isinstance(n.syntax, syn.ConditionalStatementSyntax):
        return False
    s = n.syntax
    if (len(n.conditions) != 1 or n.conditions[0].pattern is not None or
            s.label or len(s.attributes) or s.uniqueOrPriority.rawText):
        return False
    # A priority/unique chain can include checks on subsequent else-if arms.
    while isinstance(s.parent, syn.ElseClauseSyntax):
        s = s.parent.parent
        if not isinstance(s, syn.ConditionalStatementSyntax) or s.uniqueOrPriority.rawText:
            return False
    return True


def value_string(value) -> str | None:
    v = value.value if value is not None else None
    if isinstance(v, pyslang.SVInt) and v.bitWidth <= 128:
        if v.hasUnknown:
            return str(value)
        return str(int(v))
    return None


def packed_field(param, member) -> str | None:
    packed = param.value.value
    if (isinstance(packed, pyslang.SVInt) and isinstance(member, ast.FieldSymbol)
            and member.type.isIntegral and 0 < member.type.bitWidth <= 128):
        lo = member.bitOffset
        hi = lo + member.type.bitWidth - 1
        if 0 <= lo <= hi < packed.bitWidth:
            v = packed.slice(hi, lo)
            v.setSigned(member.type.isSigned)
            return str(v) if v.hasUnknown else str(int(v))
    return None


def facts(inst, manager, buf):
    """Collect decisions per *source site*. A generated site can have many values."""
    branches, generates, fields = defaultdict(set), defaultdict(set), defaultdict(set)
    processes, children = [], []
    count = 0
    params = {p.name for p in inst.body.parameters if isinstance(p, ast.ParameterSymbol)}

    def belongs(s):
        return s and s.sourceRange.start.buffer == buf and s.sourceRange.end.buffer == buf

    def visit(n):
        nonlocal count
        count += 1
        require(count < MAX_VISITS, "semantic visit limit")
        if isinstance(n, ast.InstanceSymbol):
            children.append(n.hierarchicalPath)
            return ast.VisitAction.Skip
        if isinstance(n, (ast.GenerateBlockSymbol, ast.GenerateBlockArraySymbol)):
            if isinstance(n.syntax, syn.GenerateBlockSyntax) and belongs(n.syntax):
                generates[bounds(n.syntax)].add(not n.isUninstantiated)
            if n.isUninstantiated:
                return ast.VisitAction.Skip
        if isinstance(n, ast.ConditionalStatement) and belongs(n.syntax):
            known = truth(n.conditions[0].expr) if ordinary_if(n) else None
            branches[bounds(n.syntax)].add(known)
        if isinstance(n, ast.MemberAccessExpression) and belongs(n.syntax):
            if isinstance(n.value, ast.NamedValueExpression) and isinstance(n.value.symbol, ast.ParameterSymbol):
                if n.value.symbol.name in params:
                    scalar = value_string(n.constant)
                    if scalar is None:
                        scalar = packed_field(n.value.symbol, n.member)
                    fields[n.value.symbol.name + "." + n.member.name].add(scalar)
        if isinstance(n, (ast.ProceduralBlockSymbol, ast.ContinuousAssignSymbol)) and belongs(n.syntax):
            processes.append({"kind": n.kind.name if isinstance(n, ast.ContinuousAssignSymbol)
                              else n.procedureKind.name, "line": manager.getLineNumber(n.syntax.sourceRange.start)})

    inst.body.visit(visit)
    return branches, generates, fields, processes, sorted(set(children))


def specialize(module, words, branches, generates, manager, active_only=False) -> tuple[list[Word], list[dict]]:
    """Apply nested edits to token spans, never to strings or comments."""
    from bisect import bisect_left
    starts = [w.pos for w in words]
    require(starts == sorted(set(starts)), "nonlinear source locations")
    edits, log = {}, []

    def index(n):
        lo, hi = bounds(n)
        return bisect_left(starts, lo), bisect_left(starts, hi)

    def select_arm(n):
        children = []
        while isinstance(n, syn.IfGenerateSyntax):
            children.append(n.block)
            n = n.elseClause.clause if n.elseClause else None
        if n is not None:
            children.append(n)
        if any(not isinstance(arm, syn.GenerateBlockSyntax)
               or len(generates.get(bounds(arm), ())) != 1 for arm in children):
            return None
        active = [arm for arm in children if generates[bounds(arm)] == {True}]
        return active[0] if len(active) == 1 else None

    def plan(n):
        if active_only and isinstance(n, syn.IfGenerateSyntax):
            chosen = select_arm(n)
            if chosen is not None:
                lo, hi = index(n)
                edits[lo] = (hi, index(chosen), "active generate", n, True)
        if isinstance(n, syn.GenerateBlockSyntax) and generates.get(bounds(n)) == {False}:
            lo, hi = index(n)
            edits[lo] = (hi, None, "inactive generate", n, True)
        if isinstance(n, syn.ConditionalStatementSyntax):
            values = branches.get(bounds(n), set())
            if len(values) != 1 or None in values:
                return
            choice = next(iter(values))
            arm = n.statement if choice else (n.elseClause.clause if n.elseClause else None)
            lo, hi = index(n)
            edits[lo] = (hi, index(arm) if arm else None, "if " + str(int(choice)), n, False)

    if branches or generates:
        for member in module.members:
            member.visit(plan)

    def emit(lo, hi):
        result = []
        while lo < hi:
            if lo not in edits:
                result.append(words[lo])
                lo += 1
                continue
            end, arm, reason, node, generate = edits[lo]
            require(lo < end <= hi, "overlapping source regions")
            log.append(dict(line=manager.getLineNumber(node.sourceRange.start), reason=reason,
                            start_byte=words[lo].pos, end_byte=node.sourceRange.end.offset))
            if generate and arm:
                # A constant wrapper preserves the active scope and genblk numbering.
                result.extend([Word("if"), Word("("), Word("1", "IntegerLiteral"), Word(")")])
                result.extend(emit(*arm))
            elif generate:
                # The outer generate structure stays intact, including genblk numbering.
                result.extend([Word("begin"), Word("end")])
            elif arm:
                chosen = emit(*arm)
                selected = node.statement if reason == "if 1" else node.elseClause.clause
                if (isinstance(node.parent, syn.BlockStatementSyntax)
                        and isinstance(selected, syn.BlockStatementSyntax)
                        and selected.begin.rawText == "begin" and not selected.blockName
                        and not selected.label and not selected.endBlockName and not len(selected.attributes)
                        and all(isinstance(item, syn.StatementSyntax) for item in selected.items)):
                    result.extend(chosen[1:-1])
                    lo = end
                    continue
                # A replacement must not capture the enclosing else.
                if (chosen and chosen[0].text == "begin" and chosen[-1].text == "end"
                        or isinstance(node.parent, syn.BlockStatementSyntax)):
                    result.extend(chosen)
                else:
                    result.extend([Word("begin"), *chosen, Word("end")])
            elif not isinstance(node.parent, syn.BlockStatementSyntax):
                result.append(Word(";"))
            lo = end
        return result

    return emit(0, len(words)), log


def phrases(words: list[Word], i: int):
    """Eligible lexemes and paths. No inference about signal identities."""
    w = words[i]
    if w.kind != "Identifier" or not IDENT.fullmatch(w.text):
        return
    yield (w.text,)
    path = [w.text]
    j = i + 1
    while j < len(words) and len(path) < 10:
        if (j + 1 < len(words) and words[j].text == "." and words[j+1].kind == "Identifier"):
            path.extend([words[j].text, words[j+1].text])
            j += 2
        elif (j + 2 < len(words) and words[j].text == "[" and
              words[j+1].text.isdecimal() and words[j+2].text == "]"):
            path.extend(["[", words[j+1].text, "]"])
            j += 3
        else:
            break
        yield tuple(path)


def abbreviate(words: list[Word], excluded: set[str], limit: int = 64):
    """Pick disjoint, frequent token paths. All definitions are one-level."""
    taken = excluded | {w.text for w in words} | {"IN", "OUT", "LET", "CFG"}
    candidates = defaultdict(list)
    for i in range(len(words)):
        if i and words[i-1].text in (".", "::"):
            continue
        for key in phrases(words, i):
            candidates[key].append(i)

    def gain(k, n):
        s = "".join(k)
        # Proxy for token savings. Penalise a new dictionary line.
        cost = len(k) - 1 + s.count("_") + len(s) // 9
        return (n - 1) * cost - 4

    choices = sorted(candidates, key=lambda x: (-gain(x, len(candidates[x])), x))
    names, changes, used = {}, {}, set()
    for k in choices:
        if len(names) >= limit or gain(k, len(candidates[k])) < 2:
            break
        sites = [i for i in candidates[k] if not used.intersection(range(i, i + len(k)))]
        if len(sites) < 3 or gain(k, len(sites)) < 2:
            continue
        text = "".join(k)
        parts = re.findall(r"[a-zA-Z0-9]+", text)
        hint = "".join(p[0] for p in parts).upper()
        options = [hint[:3], hint[:2], parts[-1][:2].upper(), parts[0][:3].upper()]
        options = [a for a in options if len(a) >= 2]
        options += ["S" + str(i) for i in range(1, 200)]
        name = next((s for s in options if s not in taken and IDENT.fullmatch(s) and len(s) < len(text)), None)
        if not name:
            continue
        taken.add(name)
        names[name] = text
        for i in sites:
            changes[i] = (len(k), name)
            used.update(range(i, i + len(k)))
    out, i = [], 0
    while i < len(words):
        if i in changes:
            size, name = changes[i]
            out.append(Word(name, "Identifier", words[i].pos))
            i += size
        else:
            out.append(words[i])
            i += 1
    return names, out


def layout(node, words: list[Word]) -> str:
    """An indent stands for an anonymous begin/end or the case item list."""
    block, cases, closes, breaks, labels, group = set(), set(), set(), set(), set(), set()

    named = set()

    def mark(n):
        if (isinstance(n, syn.BlockStatementSyntax) and n.begin.rawText == "begin"
                and len(n.items) and not n.endBlockName and not n.label and not len(n.attributes)):
            if n.blockName:
                named.add(n.blockName.name.location.offset)
            else:
                block.add(n.begin.location.offset)
            closes.add(n.end.location.offset)
        if isinstance(n, syn.GenerateBlockSyntax) and len(n.members) and not n.endName and not n.label:
            if n.beginName:
                named.add(n.beginName.name.location.offset)
            else:
                block.add(n.begin.location.offset)
            closes.add(n.end.location.offset)
        if isinstance(n, syn.CaseStatementSyntax) and len(n.items):
            cases.add(n.items[0].sourceRange.start.offset)
            closes.add(n.endcase.location.offset)
            for item in n.items:
                labels.add(item.sourceRange.start.offset)
        if isinstance(n, (syn.StatementSyntax, syn.MemberSyntax)):
            breaks.add(n.sourceRange.start.offset)
        if isinstance(n, syn.ExpressionStatementSyntax) and isinstance(n.parent, syn.BlockStatementSyntax):
            group.add(n.sourceRange.start.offset)
        if isinstance(n, syn.ElseClauseSyntax):
            breaks.add(n.sourceRange.start.offset)

    node.visit(mark)
    lines, row = [], []
    depth = 0

    def flush(suffix=""):
        if row or suffix:
            lines.append("  " * depth + join(row) + suffix)
            row.clear()

    for w in words:
        pos = w.pos
        if pos in closes:
            flush()
            depth -= 1
            require(depth >= 0, "indentation underflow")
            continue
        if pos in cases:
            flush(" of")
            depth += 1
        if pos in block:
            if row and row[-1].text == ":":
                row.pop()
                flush(" =>")
            else:
                if row and row[-1].text == ";":
                    flush()
                flush(":" if row else "block:")
            depth += 1
            continue
        if pos in named:
            row.append(w)
            flush()
            depth += 1
            continue
        if pos in labels:
            flush()
        if pos in breaks and row and row[-1].text in (";", "end", "endgenerate", "endfunction", "endtask"):
            if pos not in group or len(join(row)) >= 83 or row[0].text in ("if", "else", "for", "while", "repeat"):
                flush()
        if w.text in ("endgenerate", "endfunction", "endtask", "generate") or (
                w.text == "end" and row and row[-1].text == ";"):
            flush()
        row.append(w)
        if w.text in ("generate", "endgenerate", "endfunction", "endtask"):
            flush()
    flush()
    require(depth == 0, "unbalanced scope")
    return "\n".join(lines)


def decode(view: str) -> str:
    """Regenerate the specialised SV body from visible text only."""
    from ._effects_guards import CONTEXT, unfold
    header, sep, body = view.partition(CONTEXT)[0].partition(FRAME)
    body = unfold(header, body)
    from ._effects_format import read_keys, expand, unsqueeze, restore_ports, ungroup
    pretty = header.startswith("SV2 ")
    require(sep and (pretty or header.startswith(VERSION + " ")), "missing effects header")
    if pretty:
        from ._effects_format import expand_interfaces, restore_columns, restore_initial_state, restore_zeros
        from ._effects_context import restore as restore_context
        from ._effects_rules import expand as expand_rules
        from ._effects_moves import restore
        header = expand_interfaces(header)
        if '"' not in body:
            body = restore_columns(expand_rules(restore_context(body)))
            body = restore(restore_initial_state(restore_zeros(body)))
    aliases = {}
    for line in header.splitlines():
        if pretty:
            read_keys(line, aliases)
        if line.startswith("LET "):
            for definition in line[4:].split():
                key, value = definition.split("=", 1)
                require(IDENT.fullmatch(key) and key not in aliases and
                        re.fullmatch(r"[a-zA-Z_][a-zA-Z_0-9$.\[\]]*", value), "bad abbreviation")
                aliases[key] = value

    result, stack = [], []
    if pretty:
        from ._effects_format import output_aliases
        body = output_aliases(ungroup(body), aliases)
    for line in (unsqueeze(body) if pretty else body.splitlines()):
        row = line.lstrip(" ")
        width = len(line) - len(row)
        require(row and width % 2 == 0 and width <= 2 * len(stack), "bad indentation")
        if pretty:
            if '"' not in row:
                row = re.sub(r"(?<![\w$])in(?:\[\d+\])?\.", "", row)
            row = restore_ports(row, header) if row.startswith("ports ") else expand(row)
        while width < 2 * len(stack):
            result.append(stack.pop())
        if re.search(r"\bbegin:[a-zA-Z_][a-zA-Z0-9_$]*$", row):
            stack.append("end")
            result.append(row)
        elif row == "block:":
            stack.append("end")
            result.append("begin")
        elif row.endswith(" of"):
            stack.append("endcase")
            result.append(row[:-3])
        elif row.endswith(" =>") or row.endswith(":"):
            stack.append("end")
            result.append((row[:-3] + ":" if row.endswith(" =>") else row[:-1]) + " begin")
        else:
            result.append(row)
    result.extend(reversed(stack))
    code = "\n".join(result) + "\n"
    if not aliases:
        return code
    # Slang identifies the actual identifier tokens, including after sized literals.
    # A name in a string or the digit A in 4'hA cannot be substituted.
    _, _, words = reparse(code)
    offset = len(LEADER.encode())
    data = code.encode()
    out, cursor = [], 0
    for w in words:
        if w.kind == "Identifier" and w.text in aliases:
            start = w.pos - offset
            out += [data[cursor:start], aliases[w.text].encode()]
            cursor = start + len(w.text.encode())
    out.append(data[cursor:])
    return b"".join(out).decode()


def process_tree(node, words, cut, manager, buf):
    """Machine-readable local control. Keep unsupported language as explicit SV."""
    from bisect import bisect_left
    starts = [w.pos for w in words]
    counts = Counter()

    def span(n):
        lo, hi = bounds(n)
        return bisect_left(starts, lo), bisect_left(starts, hi)

    def text(n):
        i, j = span(n)
        return join(words[i:j])

    def head(n, end):
        return join(words[span(n)[0]:span(end)[0]])

    def item(n):
        where = cut[span(n)[0]].pos
        result = {"kind": n.kind.name}
        if where >= 0:
            loc = pyslang.SourceLocation(buf, where)
            result.update(line=manager.getLineNumber(loc), byte=where)
        else:
            result.update(synthetic=True)
        if isinstance(n, syn.ProceduralBlockSyntax):
            stmt = n.statement
            result["process"] = n.keyword.rawText
            if isinstance(stmt, syn.TimingControlStatementSyntax):
                result["event"] = text(stmt.timingControl)
                stmt = stmt.statement
            result["body"] = item(stmt)
        elif isinstance(n, syn.BlockStatementSyntax) and n.begin.rawText == "begin":
            result["sequence"] = [item(x) for x in n.items]
            if n.blockName:
                result["scope"] = n.blockName.name.rawText
        elif isinstance(n, syn.ConditionalStatementSyntax):
            result.update(test=text(n.predicate), check=n.uniqueOrPriority.rawText,
                          yes=item(n.statement), no=item(n.elseClause.clause) if n.elseClause else None)
        elif isinstance(n, syn.CaseStatementSyntax) and all(hasattr(x, "clause") for x in n.items):
            result["selector"] = text(n.expr)
            result["case"] = n.caseKeyword.rawText
            result["check"] = n.uniqueOrPriority.rawText
            result["mode"] = n.matchesOrInside.rawText
            result["arms"] = [{"label": head(x, x.clause), "body": item(x.clause)} for x in n.items]
        elif isinstance(n, syn.ForLoopStatementSyntax):
            result.update(loop=head(n, n.statement), body=item(n.statement))
        elif isinstance(n, (syn.GenerateRegionSyntax, syn.GenerateBlockSyntax)):
            result["members"] = [item(x) for x in n.members]
            if isinstance(n, syn.GenerateBlockSyntax) and n.beginName:
                result["scope"] = n.beginName.name.rawText
        elif isinstance(n, syn.IfGenerateSyntax):
            result.update(test=text(n.condition), yes=item(n.block),
                          no=item(n.elseClause.clause) if n.elseClause else None)
        elif isinstance(n, syn.LoopGenerateSyntax):
            result.update(loop=head(n, n.block), body=item(n.block))
        elif (isinstance(n, syn.ExpressionStatementSyntax)
              and isinstance(n.expr, syn.BinaryExpressionSyntax)
              and n.expr.kind.name.endswith("AssignmentExpression")):
            result.update(kind="write", lhs=text(n.expr.left), operator=n.expr.operatorToken.rawText,
                          rhs=text(n.expr.right), scheduled=n.expr.kind.name == "NonblockingAssignmentExpression")
        elif isinstance(n, syn.ContinuousAssignSyntax):
            result.update(kind="drive", sv=text(n))
        elif n.kind.name in {"NetDeclaration", "DataDeclaration", "EmptyStatement", "GenvarDeclaration",
                             "ParameterDeclarationStatement", "TypedefDeclaration", "PackageImportDeclaration"}:
            result["sv"] = text(n)
        else:
            result.update(sv=text(n), retained=True)
            counts["retained_sv"] += 1
        counts[result["kind"]] += 1
        return result

    members = [item(n) for n in node.members]
    return {"members": members, "counts": dict(counts)}
