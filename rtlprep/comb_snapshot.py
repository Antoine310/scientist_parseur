"""Portable, syntax-only always_comb blocks. No run-time ordering or reachability."""
from collections import Counter
from pathlib import Path

from .completeness_reference import digest
from .native_census import census
from .native_ledger import require
from .native_spans import Refused, require as supported
from .native_written import COMPOUND
from .runner import fingerprint

SCHEMA = "comb_snapshot_v1"


def extract(syntax, locate) -> dict:
    """Descend a single concrete syntax tree. Intervals use an exclusive upper bound."""
    from pyslang.parsing import Token
    supported(syntax is not None and syntax.kind.name == "AlwaysCombBlock", "other_process")
    origin = locate(syntax.keyword.location)
    supported(origin is not None, "nonphysical_process")
    tokens, starts = [], {}

    def add(t):
        if not isinstance(t, Token):
            return
        point = locate(t.location)
        supported(point and not t.isMissing and point[0] == origin[0] and t.rawText,
                  "nonphysical_token")
        supported(len(tokens) < 65536 and (not tokens or tokens[-1][:2] < point[1:]), "token_order_or_size")
        starts[t.location] = len(tokens)
        tokens.append([*point[1:], t.rawText])

    syntax.visit(add)
    frames, writes, actions = [], {}, []

    def interval(node, last=None):
        a = starts[node.getFirstToken().location]
        b = starts[(last if last is not None else node.getLastToken()).location]
        require(a <= b, "reversed interval")
        return [a, b+1]

    def expression(expr, path):
        if not hasattr(expr, "operatorToken") or expr.operatorToken.rawText not in COMPOUND | {"=", "<="}:
            return
        left, right = interval(expr.left), interval(expr.right)
        pivot = starts[expr.operatorToken.location]
        supported(left[1] == pivot and right[0] == pivot + 1 and
                  interval(expr) == [left[0], right[1]], "nonadjacent_write")
        key = tuple(tokens[pivot][:2])
        require(key not in writes, "duplicate operator")
        writes[key] = dict(start=left[0], operator=pivot, stop=right[1], path=path)

    def visit(stmt, path, depth):
        supported(depth < 256 and len(path) < 128, "nesting_budget")
        kind = stmt.kind.name
        if kind == "SequentialBlockStatement":
            for item in stmt.items:
                visit(item, path, depth+1)
        elif kind == "ExpressionStatement":
            expression(stmt.expr, path)
        elif kind in ("ConditionalStatement", "CaseStatement", "ForLoopStatement"):
            end = stmt.closeParen
            if kind == "CaseStatement" and stmt.matchesOrInside.rawText:
                end = stmt.matchesOrInside
            i = len(frames)
            labels = []
            frames.append(dict(kind=kind, header=interval(stmt, end), labels=labels))
            if kind == "ConditionalStatement":
                visit(stmt.statement, path+[[i, "then"]], depth+1)
                if stmt.elseClause is not None:
                    visit(stmt.elseClause.clause, path+[[i, "else"]], depth+1)
            elif kind == "CaseStatement":
                for j, item in enumerate(stmt.items):
                    supported(item.kind.name in ("StandardCaseItem", "DefaultCaseItem"), "case_form")
                    last = item.colon if item.colon.rawText else item.defaultKeyword
                    labels.append(interval(item, last))
                    visit(item.clause, path+[[i, "label"+str(j)]], depth+1)
            else:
                for init in stmt.initializers:
                    expression(init, path+[[i, "init"]])
                for step in stmt.steps:
                    expression(step, path+[[i, "step"]])
                visit(stmt.statement, path+[[i, "body"]], depth+1)
        elif kind in ("ImmediateAssertStatement", "JumpStatement"):
            if kind == "JumpStatement":
                keyword = stmt.breakOrContinue.rawText
                supported(keyword in ("break", "continue") and any(
                    role == "body" and frames[i]["kind"] == "ForLoopStatement" for i, role in path),
                    "other_jump")
                action = keyword.title()
            else:
                supported(stmt.action.statement is not None and
                          stmt.action.statement.kind.name == "EmptyStatement" and
                          stmt.action.elseClause is None, "assertion_actions")
                action = "ImmediateAssertion"
            actions.append(dict(kind=action, span=interval(stmt), path=path))
        elif kind not in ("EmptyStatement", "DataDeclaration", "TypedefDeclaration"):
            raise Refused("statement_" + kind)

    visit(syntax.statement, [], 0)
    return dict(at=origin, file=origin[0], tokens=tokens, frames=frames, writes=writes, actions=actions)


def build(design, root: Path, ref: dict) -> dict:
    """Index writes only after a one-to-one binding to the elaborated process."""
    from pyslang import ast
    pending, blocks, material = {}, {}, {}
    total = 0

    def observe(o, s, family, node, locate):
        nonlocal total
        if family == "process" and node.procedureKind.name == "AlwaysComb":
            proc = dict(instance=o, slot=s, slots=[])
            blocks[o, s] = proc
            try:
                payload = extract(node.syntax, locate)
            except Refused as exc:
                proc.update(status="refused", reason=str(exc))
            else:
                total += len(payload["tokens"])
                require(total <= 5_000_000, "snapshot token budget")
                material[o, s] = payload
                proc.update(status="indexed", writes={})

            def mark(child):
                if isinstance(child, ast.AssignmentExpression):
                    require((o, child) not in pending, "two assignment parents")
                    pending[o, child] = s

            node.body.visit(mark)
        elif family == "assignment" and (o, node) in pending:
            parent = pending.pop((o, node))
            proc = blocks[o, parent]
            proc["slots"].append(s)
            if proc["status"] == "refused":
                return
            data = material[o, parent]
            sy = node.syntax
            t = getattr(sy, "operatorToken", None)
            loc = locate(t.location) if t is not None else None
            write = data["writes"].pop(tuple(loc[1:]), None) if loc and loc[0] == data["file"] else None
            if (not write or node.timingControl is not None or
                    (t.rawText not in COMPOUND if node.isCompound else
                     t.rawText != ("<=" if node.isNonBlocking else "="))):
                proc.pop("writes")
                proc.update(status="refused", reason="unbound_operator")
                return
            proc["writes"][str(s)] = write

    require(census(design, root, observe_location=observe) == dict(ref, source_fingerprint=fingerprint(design))
            and not pending, "elaboration drift")
    for key, proc in blocks.items():
        if proc["status"] == "indexed":
            data = material[key]
            if data.pop("writes"):
                proc.pop("writes")
                proc.update(status="refused", reason="extra_syntax_write")
            else:
                proc.update(data)
    return dict(schema=SCHEMA, configuration_id=ref["configuration_id"],
                population_sha256=ref["population_sha256"], files=ref["files"],
                checksums=ref["configuration"]["files"], blocks=list(blocks.values()),
                counts=dict(Counter(row["status"] for row in blocks.values())))


def lookup(block: dict, slot: int) -> dict:
    """Read fields from an indexed block, with the control context of all side actions."""
    require(type(slot) is int and slot in block["slots"], "unknown assignment")
    if block["status"] == "refused":
        return dict(status="refused", reason=block["reason"])
    require(block["status"] == "indexed", "unknown block status")
    tokens = block["tokens"]

    def words(span):
        a, b = span
        require(type(a) is int and type(b) is int and 0 <= a < b <= len(tokens), "invalid interval")
        return [t[2] for t in tokens[a:b]]

    def point(i):
        return [block["file"], *tokens[i][:2]]

    def frames(path):
        result = []
        previous = -1
        for index, role in path:
            require(type(index) is int and previous < index < len(block["frames"]), "invalid frame")
            previous = index
            frame = block["frames"][index]
            valid = {"ConditionalStatement": {"then", "else"}, "ForLoopStatement": {"init", "step", "body"},
                     "CaseStatement": {"label"+str(j) for j in range(len(frame["labels"]))}}
            require(role in valid[frame["kind"]], "invalid alternative")
            result.append(dict(at=point(frame["header"][0]), role=role, header=words(frame["header"]),
                               labels=[words(label) for label in frame["labels"]]))
        return result

    w = block["writes"][str(slot)]
    i = w["operator"]
    lhs, rhs = words((w["start"], i)), words((i+1, w["stop"]))
    actions = [dict(kind=a["kind"], at=point(a["span"][0]), words=words(a["span"]),
                    path=frames(a["path"])) for a in block["actions"]]
    return dict(status="syntax_only", instance=block["instance"], process=block["slot"],
                at=block["at"], slot=slot, operator_at=point(i), lhs=lhs, operator=tokens[i][2],
                rhs=rhs, path=frames(w["path"]), actions=actions)
