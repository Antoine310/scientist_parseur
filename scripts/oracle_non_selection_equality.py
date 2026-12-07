"""Independent comparison oracle frozen from the certified residual and AST."""
from collections import Counter, defaultdict

from scripts.oracle_non_selection_literal_mux_pr168 import dereference, fingerprint, residual, source_location


ALU = {
    ("cv32e40p_alu.sv", 343): ("Equality", "is_equal_clip", "operand_a_i", "operand_b_eq", 32, False),
    ("cv32e40p_alu.sv", 818): ("Equality", "extract_is_signed", "operator_i", ("ALU_BEXT", 40, 7), 7, False),
}
CORE = {
    **ALU,
    ("cv32e40p_obi_interface.sv", 201): ("Equality", "trans_ready_o", "state_q", ("TRANSPARENT", 0, 1), 1, False),
    ("cv32e40p_controller.sv", 297): ("Equality", "branch_in_id", "ctrl_transfer_insn_in_id_i",
                                     ("BRANCH_COND", 3, 2), 2, False),
    ("cv32e40p_id_stage.sv", 1598): ("Equality", "branch_in_ex_o", "ctrl_transfer_insn_in_id",
                                     ("BRANCH_COND", 3, 2), 2, True),
    ("cv32e40p_mult.sv", 219): ("Equality", "int_is_msu", "operator_i", ("MUL_MSU32", 1, 3), 3, False),
}
EXPECTED = {
    "core": (CORE, "8f3b3776db02a5e82775c823cee9d54901b77a7fd4ec1ffe0e397c25182d82ae",
             244, "2adc34c82bb8f4ae6c4e79879db6a5027f6e0b333f8e9157054b7fb65e75f430"),
    "alu": (ALU, "6979c34cd1e564decc0e13be2fc3a7cce9cd160e5749ac18f207e96022db1649",
            25, "1c599e15fa824aba65a40d2bb19a720d2dec0e62adcf41fbde3456dd9cbf93d3"),
}


def declarations(ast):
    result = defaultdict(list)
    todo = [ast]
    while todo:
        node = todo.pop()
        if isinstance(node, dict):
            if node.get("kind") in ("EnumValue", "Parameter"):
                result[str(node["addr"]) + " " + node["name"]].append(node)
            todo.extend(x for x in node.values() if isinstance(x, (dict, list)))
        elif isinstance(node, list):
            todo.extend(node)
    return result


def numeric(raw):
    if "'" not in raw:
        return int(raw)
    _, value = raw.split("'", 1)
    return int(value[1:], {"b": 2, "o": 8, "h": 16, "d": 10}[value[0].lower()])


def compare_scope(expr):
    if expr.get("kind") != "BinaryOp" or expr.get("op") not in ("Equality", "Inequality"):
        return False
    for side in ("left", "right"):
        leaf = expr[side]
        if leaf["kind"] == "Conversion":
            if leaf["operand"]["kind"] != "IntegerLiteral":
                return False
        elif leaf["kind"] not in ("NamedValue", "IntegerLiteral"):
            return False
    return True


def check_model(ast, decls, owner, expr, model):
    width = model["width"]
    names = []
    fixed = []
    for side in ("left", "right"):
        source, part = expr[side], model[side]
        if source["kind"] == "NamedValue" and source["symbol"] not in decls:
            name = source["symbol"].split(" ", 1)[1]
            assert part["signal"] == owner + "." + name
            assert part["bits_lsb_first"] == list(range(width))
            names.append(name)
            fixed.append(None)
            continue
        if source["kind"] == "NamedValue":
            decl, = decls[source["symbol"]]
            value = numeric(decl["value"])
            assert int(decl["value"].split("'")[0]) == width
            if decl["kind"] == "EnumValue":
                assert dereference(ast, part["enum_member_ast_path"]) is decl
                assert part["member"] == decl["name"]
            else:
                assert part["parameter"] == decl["name"] and decl["isLocal"] is True
            names.append((decl["name"], value, width))
        else:
            leaf = source.get("operand", source)
            value = numeric(leaf["value"])
            names.append(value)
        fixed.append(value)
        assert part["constant"] == value
        assert part["bits_lsb_first"] == [int(x) for x in f"{value:0{width}b}"[::-1]]
    assert model["operator"] == expr["op"]
    equality = expr["op"] == "Equality"
    assert model["reduction"] == ("all_pairs_equal" if equality else "any_pair_differs")
    pairs = model["coordinates"]
    assert pairs == [{"left_position": bit, "right_position": bit} for bit in range(width)]
    words = sorted({0, (1 << width) - 1, *(1 << i for i in range(width)), *(v for v in fixed if v is not None)})
    domains = [words if value is None else [value] for value in fixed]
    for a in domains[0]:
        for b in domains[1]:
            actual = all(((a >> p["left_position"]) ^ (b >> p["right_position"])) & 1 == 0 for p in pairs)
            assert (actual if equality else not actual) == ((a == b) if equality else (a != b))
    return names, width, len(domains[0]) * len(domains[1])


def verify(design, report, rows, ast):
    decls = declarations(ast)
    eligible = {r["ast_path"]: r for r in rows if compare_scope(dereference(ast, r["non_conversion_ast_path"]))}
    known, refused, paths = {}, Counter(), set()
    normalized = []
    comparisons = coordinates = 0
    for record in report["items"]:
        path = record["ast_path"]
        original = eligible.pop(path)
        assert original == {k: v for k, v in record.items() if k not in ("reason", "candidate")}
        assert ("candidate" in record) != ("reason" in record)
        if "reason" in record:
            refused[record["reason"]] += 1
            continue
        node = dereference(ast, path)
        expr, model = node["right"], record["candidate"]
        target = node["left"]["symbol"].split(" ", 1)[1]
        assert model["target"] == {"signal": record["instance"] + "." + target, "type": "logic", "bits_lsb_first": [0]}
        assert model["nonblocking"] is node["isNonBlocking"]
        names, width, count = check_model(ast, decls, record["instance"], expr, model)
        site = source_location(record)
        assert site not in known
        item = (expr["op"], target, *names, width, node["isNonBlocking"])
        known[site] = item
        normalized.append([path, record["instance"], *item])
        paths.add(path)
        coordinates += width
        comparisons += count
    assert not eligible and not report["historical_graph_promoted"] and report["new_historical_edges"] == 0
    assert report["counts"] == {"sites": len(known) + sum(refused.values()), "admitted": len(known),
                               "refused": sum(refused.values()), "operand_coordinate_pairs": coordinates,
                               "refusals_by_reason": dict(refused)}
    remaining = residual([row for row in rows if row["ast_path"] not in paths])
    if design == "fixture":
        assert {k[1]: v for k, v in known.items()} == {
            14: ("Equality", "equal_o", "a", "b", 4, False),
            15: ("Inequality", "mismatch_o", "a", 6, 4, False),
            16: ("Equality", "enum_o", "mode_q", ("ON", 3, 2), 2, False),
            17: ("Equality", "package_o", "a", ("CHECK", 9, 4), 4, False),
            18: ("Equality", "sampled_o", "a", "b", 4, True),
        }, (known, refused)
        assert refused == {"comparison_requires_distinct_runtime_inputs": 1}
    else:
        expected, digest, count, residual_digest = EXPECTED[design]
        assert known == expected and not refused, (known, refused)
        assert fingerprint(normalized) == digest
        assert remaining == {"sites": count, "path_instance_sha256": residual_digest}
    return remaining, comparisons
