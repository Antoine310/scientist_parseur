"""Declaration names and field references anchored in pinned physical files."""
from collections import Counter, defaultdict

from .native_census import census
from .native_spans import Refused, require
from .raw_anchors import lex, source_bytes

FAMILIES = ("variable", "net", "parameter", "genvar", "port", "type_alias",
            "subroutine", "instance", "member_access")


def identity(family, node, locate):
    from pyslang import ast
    s = node.syntax
    require(s is not None, "no_syntax")
    if family == "member_access":
        while s.kind.name == "ParenthesizedExpression":
            s = s.expression
        require(isinstance(node.member, ast.FieldSymbol) and s.kind.name == "ScopedName"
                and s.separator.rawText == "." and s.right.kind.name == "IdentifierName", "member_form")
        use = locate(s.right.getFirstToken().location)
        dot = locate(s.separator.location)
        require(use and dot and use[0] == dot[0] and dot < use, "nonphysical_member")
        symbol = node.member
        detail = dict(use=use, dot=dot)
    else:
        symbol = node
        detail = {}
        if family == "parameter" and s.kind.name == "IdentifierName":
            raise Refused("implicit_parameter")
    anchor = locate(symbol.location)
    require(symbol.name and anchor, "no_physical_name")
    return dict(name=symbol.name, declaration=anchor, **detail)


def identifiers(design, root, reference, *, observe_source=None):
    rows, requests = defaultdict(list), defaultdict(list)

    def visit(path, slot, family, node, locate):
        if family not in FAMILIES:
            return
        row = dict(slot=slot)
        rows[path].append(row)
        try:
            row.update(status="matched", **identity(family, node, locate))
        except Refused as exc:
            row["status"] = str(exc)
            return
        for key in ("declaration", "use", "dot"):
            if key in row:
                file, line, col = row[key]
                requests[file].append((row, (line, col), "." if key == "dot" else row["name"]))

    if census(design, root, observe_location=visit, observe_source=observe_source) != reference:
        raise ValueError("changed identifier reference")
    for file, group in requests.items():
        name = reference["files"][file]
        tokens, diag = lex(source_bytes(root, name, reference["configuration"]["files"][name]))
        if diag:
            raise ValueError("lexical diagnostics")
        for row, loc, text in group:
            if loc not in tokens or tokens[loc][2] != text:
                row["status"] = "token_mismatch"
    return dict(schema="native_identifiers_v1", configuration_id=reference["configuration_id"],
                population_sha256=reference["population_sha256"], items=dict(rows),
                totals=dict(Counter(r["status"] for group in rows.values() for r in group)))
