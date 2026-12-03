"""Independent AST and word-level oracle for composed predicates."""
from collections import Counter
import operator

from scripts.oracle_non_selection_equality import check_model, compare_scope, declarations, numeric
from scripts.oracle_non_selection_literal_mux_pr168 import dereference, fingerprint, residual


EXPECTED = {
    "core": (16, {"compare": 48, "input": 14, "gate": 46},
             "e7a4db8b8e7b70e9fe99528673c710236bf4ae5dcdc433eabb32d45fb5a1768b",
             217, "3d26c3dd78577ed50ab71b42719209eff0611bb72c8b4f8d58cb335c74317245"),
    "alu": (6, {"compare": 35, "input": 2, "gate": 31},
            "44c18dbc60f9f20f65033b02671bf728868cbf07c2c679d4278883390d01488e",
            18, "b109972edf93b2c22726a1f513943379f4589115b8b5dd72e304312bdefd1b94"),
}
BINARY = {"BinaryAnd": operator.and_, "LogicalAnd": operator.and_, "BinaryOr": operator.or_,
          "LogicalOr": operator.or_, "BinaryXor": operator.xor}
UNARY = {"LogicalNot", "BitwiseNot"}


def structure(expr, path=""):
    if expr.get("type") != "logic":
        return None
    if expr["kind"] == "NamedValue" or compare_scope(expr):
        return [(path, expr, "input" if expr["kind"] == "NamedValue" else "compare")]
    if expr["kind"] == "UnaryOp" and expr["op"] in UNARY:
        children = ("operand",)
    elif expr["kind"] == "BinaryOp" and expr["op"] in BINARY:
        children = ("left", "right")
    else:
        return None
    subtrees = [structure(expr[key], path + "/" + key) for key in children]
    if None in subtrees:
        return None
    return [step for subtree in subtrees for step in subtree] + [(path, expr, "gate")]


def evaluate_ast(expr, declared, values):
    kind = expr["kind"]
    if kind == "NamedValue":
        declaration = declared.get(expr["symbol"])
        return numeric(declaration[0]["value"]) if declaration else values[expr["symbol"].split(" ", 1)[1]]
    if kind == "IntegerLiteral":
        return numeric(expr["value"])
    if kind == "Conversion":
        return evaluate_ast(expr["operand"], declared, values)
    if kind == "UnaryOp":
        return int(not evaluate_ast(expr["operand"], declared, values))
    a, b = (evaluate_ast(expr[side], declared, values) for side in ("left", "right"))
    op = expr["op"]
    if op in ("Equality", "Inequality"):
        return int((a == b) == (op == "Equality"))
    return int(BINARY[op](a, b))


def evaluate_report(program, values):
    stack = []
    for term in program:
        if "input" in term:
            stack.append(values[term["input"]["signal"].rsplit(".", 1)[1]])
        elif "comparison" in term:
            compare = term["comparison"]
            args = [p["constant"] if "constant" in p else values[p["signal"].rsplit(".", 1)[1]]
                    for p in (compare["left"], compare["right"])]
            result = all(((args[0] >> b["left_position"]) ^ (args[1] >> b["right_position"])) & 1 == 0
                         for b in compare["coordinates"])
            stack.append(int(result == (compare["reduction"] == "all_pairs_equal")))
        elif term["operator"] in UNARY:
            stack[-1] = int(not stack[-1])
        else:
            right = stack.pop()
            stack[-1] = BINARY[term["operator"]](stack[-1], right)
    result, = stack
    return result


def target_name(ast, path, owner, lhs):
    address, signal = lhs["symbol"].split(" ", 1)
    segments = path.split("/")
    blocks = []
    for stop in range(1, len(segments)):
        scope = dereference(ast, "/".join(segments[:stop + 1]))
        if not isinstance(scope, dict):
            continue
        if scope.get("kind") == "InstanceBody":
            blocks.clear()
        elif scope.get("kind") == "GenerateBlock":
            blocks.append(scope)
    for i, block in reversed(list(enumerate(blocks))):
        if any(str(member.get("addr")) == address and member.get("name") == signal
               for member in block["members"]):
            return ".".join([owner, *(entry["name"] for entry in blocks[:i + 1]), signal])
    return owner + "." + signal


def verify(design, report, rows, ast):
    declared = declarations(ast)
    eligible = {}
    for row in rows:
        expression = dereference(ast, row["non_conversion_ast_path"])
        tree = structure(expression)
        roles = {step[2] for step in tree or ()}
        if {"compare", "gate"} <= roles:
            eligible[row["ast_path"]] = row, expression, tree
    expected_programs, paths, fixture = [], set(), set()
    counts, refused = Counter(), Counter()
    checks = 0

    for record in report["items"]:
        path = record["ast_path"]
        original, expression, tree = eligible.pop(path)
        assert original == {k: v for k, v in record.items() if k not in ("reason", "candidate")}
        assert ("candidate" in record) != ("reason" in record)
        if "reason" in record:
            refused[record["reason"]] += 1
            continue
        model, owner = record["candidate"], record["instance"]
        assignment = dereference(ast, path)
        target = assignment["left"]["symbol"].split(" ", 1)[1]
        qualified = target_name(ast, path, owner, assignment["left"])
        assert model["target"] == {"signal": qualified, "type": "logic", "bits_lsb_first": [0]}
        assert model["nonblocking"] is assignment["isNonBlocking"]
        assert model["guard_feasibility"] == model["functional_influence"] == "not_proven"
        assert model["model_domain"] == "defined_binary_inputs_only"
        program = model["postfix"]
        assert len(program) == len(tree)
        signature = []
        widths, probes = {}, {}

        def add_input(name, width, nearby=()):
            assert widths.setdefault(name, width) == width
            probes.setdefault(name, {0, (1 << width) - 1, *(1 << bit for bit in range(width))}).update(nearby)

        for term, (subpath, expr, role) in zip(program, tree):
            assert term["rhs_path"] == subpath
            counts[role] += 1
            if role == "gate":
                assert term["operator"] == expr["op"]
                signature.append([subpath, "gate", expr["op"]])
            elif role == "input":
                name = expr["symbol"].split(" ", 1)[1]
                assert term["input"] == {"signal": owner + "." + name, "type": "logic", "bits_lsb_first": [0]}
                add_input(name, 1)
                signature.append([subpath, "signal", name])
            else:
                cmp = term["comparison"]
                names, width, comparisons = check_model(ast, declared, owner, expr, cmp)
                checks += comparisons
                for pos, name in enumerate(names):
                    if isinstance(name, str):
                        other = names[1 - pos]
                        boundary = (other[1],) if isinstance(other, tuple) else (other,) if isinstance(other, int) else ()
                        add_input(name, width, boundary)
                signature.append([subpath, "compare", expr["op"], *names, width])
        assert model["runtime_signals"] == [owner + "." + name for name in sorted(widths)]
        # Vary each exact runtime identity over boundary words while all
        # other identities take the common zero or common max assignment.
        for fill in (0, 1):
            values = {name: ((1 << width) - 1) * fill for name, width in widths.items()}
            for name in sorted(widths):
                old = values[name]
                for word in sorted(probes[name]):
                    values[name] = word
                    assert evaluate_report(program, values) == evaluate_ast(expression, declared, values)
                    checks += 1
                values[name] = old

        expected_programs.append([path, owner, record["context"], target, assignment["isNonBlocking"], signature])
        paths.add(path)
        fixture.add(target)

    assert not eligible and not report["historical_graph_promoted"] and report["new_historical_edges"] == 0
    assert report["counts"] == {"sites": len(paths) + sum(refused.values()), "admitted": len(paths),
                               "refused": sum(refused.values()), "instructions": dict(counts),
                               "refusals_by_reason": dict(refused)}
    remaining = residual([row for row in rows if row["ast_path"] not in paths])
    if design == "fixture":
        assert fixture == {"logic_o", "enum_o", "sampled_o"} and refused == {"comparison_requires_distinct_runtime_inputs": 1}
    else:
        count, shape, digest, population, residue = EXPECTED[design]
        assert (len(paths), dict(counts), fingerprint(expected_programs), refused) == (count, shape, digest, {}), (
            len(paths), counts, fingerprint(expected_programs), refused)
        assert remaining == {"sites": population, "path_instance_sha256": residue}
    return remaining, checks
