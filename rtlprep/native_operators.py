"""Join elaborated operator identities to independently lexed physical tokens."""
from collections import Counter, defaultdict

from .native_census import census
from .operator_oracle import expected
from .raw_anchors import lex, source_bytes

FAMILIES = {"unary_operator", "binary_operator"}


def operators(design, root, reference):
    rows = defaultdict(list)
    files = defaultdict(list)

    def visit(path, slot, family, node, locate):
        if family not in FAMILIES:
            return
        row = dict(slot=slot, operation=node.op.name)
        rows[path].append(row)
        syntax = node.syntax
        while syntax is not None and syntax.kind.name == "ParenthesizedExpression":
            syntax = syntax.expression
        if syntax is None or not hasattr(syntax, "operatorToken"):
            row["status"] = "no_operator_syntax"
            return
        token = syntax.operatorToken
        loc = locate(token.location)
        if loc is None:
            row["status"] = "non_file_token"
            return
        row["location"] = loc
        if token.rawText in ("++", "--") and hasattr(syntax, "operand"):
            row["operand"] = locate(syntax.operand.getFirstToken().location)
        files[loc[0]].append((row, family, token.rawText))

    if census(design, root, observe_location=visit) != reference:
        raise ValueError("changed operator census")
    for file, entries in files.items():
        name = reference["files"][file]
        raw = source_bytes(root, name, reference["configuration"]["files"][name])
        tokens, diagnostics = lex(raw)
        if diagnostics:
            raise ValueError("raw lexical diagnostics")
        for row, family, spelling in entries:
            loc = row["location"]
            token = tokens.get(tuple(loc[1:]))
            if not token or token[2] != spelling:
                row["status"] = "raw_disagreement"
                continue
            row["token"] = spelling
            op = expected(family, spelling, loc, row.get("operand"))
            row["status"] = ("unqualified" if op is None else
                             "matched" if op == row["operation"] else "operation_disagreement")
    return dict(schema="native_operator_fidelity_v1", configuration_id=reference["configuration_id"],
                population_sha256=reference["population_sha256"], items=dict(rows),
                totals=dict(Counter(r["status"] for group in rows.values() for r in group)))
