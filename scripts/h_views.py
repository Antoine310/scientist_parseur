"""Frozen monofile contrasts. Builders see source bytes only."""
from collections import defaultdict
import json

from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from rtlprep.port_reader import unpack
from rtlprep.raw_anchors import lex
from rtlprep.representation import render as serialize
from rtlprep.scope_values import elaborate
from scripts.h_isolation import render

ARMS = ("R0", "R1", "I", "R2", "R3", "R4", "R9")
GUIDE = {
    "I": "Numbered RTL and syntax index. Sites include inactive code.",
    "R2": "JSON line records with syntax and active instances by module.",
    "R3": "JSON [schema,scope,columns]. Each column is [pool,indices]. Row i uses pool[indices[i]].",
    "R4": "Tab separated JSON cells after metadata and column names.",
    "R9": "JSON relations [zero-based excerpt index,attributes] with RTL excerpt pool.",
}


def syntax_index(rtl):
    from pyslang import syntax

    tree = syntax.SyntaxTree.fromText(rtl.decode(), "target.sv")
    require(not len(tree.diagnostics), "syntax diagnostics")
    sites = []

    def visit(node):
        kind = node.kind.name
        if kind not in ("ModuleDeclaration", "AssignmentExpression", "NonblockingAssignmentExpression"):
            return
        span = node.sourceRange
        lo, hi = [tree.sourceManager.getLineNumber(loc) for loc in (span.start, span.end)]
        name = node.header.name.valueText if kind == "ModuleDeclaration" else str(node.left).strip()
        sites.append([kind, name, lo, hi])

    tree.root.visit(visit)
    return sites


def projection(rtl, top):
    sites = syntax_index(rtl)
    active = elaborate({"target.sv": rtl}, top)
    modules = defaultdict(list)
    for path, row in active["instances"].items():
        modules[row["module"]].append(path)
    rows = []
    for n, line in enumerate(rtl.decode().splitlines(), 1):
        inside = [s for s in sites if s[2] <= n <= s[3]]
        owners = [s[1] for s in inside if s[0] == "ModuleDeclaration"]
        rows.append(dict(line=n, excerpt=line, modules=owners,
                         paths=sorted(p for m in owners for p in modules[m]),
                         assignments=[s[:2] for s in inside if s[0] != "ModuleDeclaration"]))
    return dict(schema="lines/1", scope=dict(top=top, active=active["instances"]), records=rows)


def hybrid(doc):
    pool, relations = {}, []
    for row in doc["records"]:
        i = pool.setdefault(row["excerpt"], len(pool))
        relations.append([i, {k: v for k, v in row.items() if k != "excerpt"}])
    return encode(dict(schema=doc["schema"], scope=doc["scope"], relations=relations,
                       rtl=list(pool), lines=len(relations)))


def decode(mode, buf):
    if mode != "R9":
        return unpack(mode, buf)
    obj = json.loads(buf)
    rows = []
    for i, attrs in obj["relations"]:
        require(type(i) is int and 0 <= i < len(obj["rtl"]) and "excerpt" not in attrs, "reference")
        rows.append(dict(attrs, excerpt=obj["rtl"][i]))
    require(len(rows) == obj["lines"], "line count")
    return dict(schema=obj["schema"], scope=obj["scope"], records=rows)


def build(rtl, mode, top="target"):
    require(mode in ARMS, "arm")
    lines = rtl.decode().splitlines()
    numbers = list(range(1, len(lines)+1))
    if mode == "R1":
        tokens, diagnostics = lex(rtl)
        require(not diagnostics, "lexical diagnostics")
        numbers = sorted({n for n, _ in tokens})
    if mode in ("R0", "R1", "I"):
        source = [f"{i} {lines[i-1]}" for i in numbers]
        if mode == "I":
            source = dict(lines=source, sites=syntax_index(rtl))
        return numbers, source
    doc = projection(rtl, top)
    buf = hybrid(doc) if mode == "R9" else serialize(doc, mode)
    require(encode(decode(mode, buf)) == encode(doc), "non-reversible projection")
    return numbers, buf.decode()


def message(instructions, task, mode, source):
    # Reuse the H5 allowlist. The source is already prepared, never re-read a key.
    obj = json.loads(render(instructions, b"", task))
    obj["source"] = source
    if mode in GUIDE:
        obj["guide"] = GUIDE[mode]
        if mode != "I":
            obj["guide"] += (" Line numbers are physical. Assignments are syntax only. "
                             "Paths identify module instances, not active statements.")
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def control():
    rtl = b"module target(input logic clk,d,output logic q);\n\n always_ff @(posedge clk) q <= d;\nendmodule\n"
    task = dict(initial=0, steps=[dict(a=0, b=1, d=3)])
    sizes = {}
    for mode in ARMS:
        numbers, src = build(rtl, mode)
        raw = message(b"fixture", task, mode, src)
        if mode == "R0":
            require(raw == render(b"fixture", rtl, task), "baseline drift")
        sizes[mode] = len(numbers)
    return sizes


if __name__ == "__main__":
    print(json.dumps(control(), sort_keys=True))
