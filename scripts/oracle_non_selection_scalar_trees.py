"""Profile composed scalar Boolean RHSs from the certified PR168 member archive."""

import argparse
from collections import Counter
import hashlib
import json
import operator
from pathlib import Path
import zipfile

from scripts.oracle_non_selection_literal_mux_pr168 import dereference, fingerprint, residual


BINARY = {"BinaryAnd": operator.and_, "LogicalAnd": operator.and_,
          "BinaryOr": operator.or_, "LogicalOr": operator.or_, "BinaryXor": operator.xor}
UNARY = {"LogicalNot", "BitwiseNot"}
EXPECTED = {
    "core": (28, 5, 908, "00ab1970c41feee179b0b889ed5722c6d88f6e798dd3116864e1b37b1ff24ac3",
             "3c014430559d44bdb0773d2c519b41f61c0a6b4dd4a45f756db39ba07438be82"),
    "alu": (0, 2, 0, "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945",
            "bc32537b1dc511ef3c66c6c98843993219233263de63e43b0796bb58b7df415b"),
}


def archive_case(bundle, number, design):
    path, = [name for name in bundle.namelist()
             if name.startswith(f"pr{number}/") and name.endswith("/summary.json")]
    summary = json.loads(bundle.read(path))
    assert summary["status"] == "passed"
    case = summary["cases"][design]
    raw = bundle.read(path.rsplit("/", 1)[0] + "/" + case["detail_file"])
    assert hashlib.sha256(raw).hexdigest() == case["detail_sha256"]
    return case, json.loads(raw)


def archived_residual(bundle, design):
    first, census = archive_case(bundle, 156, design)
    base = {r["ast_path"]: r for r in census["items"]}
    assert len(base) == len(census["items"])
    for number in range(157, 169):
        case, report = archive_case(bundle, number, design)
        assert case["input_sha256"] == first["input_sha256"]
        for row in (report["fills"] if number == 160 else report)["items"]:
            if "candidate" in row:
                source = base.pop(row["ast_path"])
                assert source == {k: v for k, v in row.items() if k != "candidate"}
    rows = list(base.values())
    assert residual(rows) == case["remaining"]
    ast_file, = [name for name in bundle.namelist() if name.startswith("pr80/")
                 and f"/{design}/" in name and name.endswith("/elaborated_ast.json")]
    ast = bundle.read(ast_file)
    assert hashlib.sha256(ast).hexdigest() == first["input_sha256"]["elaborated_ast.json"]
    return rows, json.loads(ast)


def circuit(expr):
    kind = expr.get("kind")
    if kind == "NamedValue":
        return expr
    if kind == "UnaryOp" and expr["op"] in UNARY:
        arg = circuit(expr["operand"])
        return (expr, arg) if arg is not None else None
    if kind == "BinaryOp" and expr["op"] in BINARY:
        left, right = (circuit(expr[key]) for key in ("left", "right"))
        return (expr, left, right) if left is not None and right is not None else None
    return None


def expressions(tree):
    if isinstance(tree, dict):
        yield tree
    else:
        yield tree[0]
        for child in tree[1:]:
            yield from expressions(child)


def truth_bits(tree, terminals):
    valuations = 1 << len(terminals)
    mask = (1 << valuations) - 1
    patterns = {symbol: sum(((i >> bit) & 1) << i for i in range(valuations))
                for bit, symbol in enumerate(terminals)}

    def compute(expr):
        if isinstance(expr, dict):
            return patterns[expr["symbol"]]
        node, *children = expr
        if node["op"] in UNARY:
            return mask ^ compute(children[0])
        return BINARY[node["op"]](compute(children[0]), compute(children[1]))

    return valuations, format(compute(tree), "x")


def profile(bundle, design):
    rows, ast = archived_residual(bundle, design)
    proposed, refused, paths = [], Counter(), set()
    valuations = 0
    for row in rows:
        expression = dereference(ast, row["non_conversion_ast_path"])
        tree = circuit(expression)
        if tree is None or isinstance(tree, dict):
            continue
        nodes = list(expressions(tree))
        if sum(n["kind"] != "NamedValue" for n in nodes) < 2:
            continue
        path = row["ast_path"]
        assignment = dereference(ast, path)
        lhs = assignment["left"]
        if lhs["kind"] != "NamedValue" or assignment["right"] is not expression:
            refused["non_direct"] += 1
            continue
        if {lhs["type"], assignment["type"], *(node["type"] for node in nodes)} != {"logic"}:
            refused["non_scalar"] += 1
            continue
        symbols = {node["symbol"] for node in nodes if node["kind"] == "NamedValue"}
        if lhs["symbol"] in symbols:
            refused["target_alias"] += 1
            continue
        ordered = sorted(symbols, key=lambda x: x.split(" ", 1)[1])
        names = [name.split(" ", 1)[1] for name in ordered]
        assert len(names) == len(set(names)) <= 9
        count, bits = truth_bits(tree, ordered)
        paths.add(path)
        valuations += count
        proposed.append([path, row["instance"], row["context"], assignment["isNonBlocking"],
                         lhs["symbol"].split(" ", 1)[1], names, bits])
    remaining = residual([row for row in rows if row["ast_path"] not in paths])
    digest = fingerprint(proposed)
    assert (len(proposed), sum(refused.values()), valuations, digest,
            remaining["path_instance_sha256"]) == EXPECTED[design]
    return {"potential_admissions": len(proposed), "refusals_by_shape": dict(refused),
            "valuation_rows": valuations, "table_sha256": digest, "projected_remaining": remaining}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    with zipfile.ZipFile(parser.parse_args().archive) as archive:
        print(json.dumps({design: profile(archive, design) for design in ("core", "alu")}, indent=2))
