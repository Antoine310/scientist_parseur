"""Independent bitset oracle for binary guards selecting nominal enum members."""
from collections import Counter

from scripts.oracle_non_selection_enum_transfers import NOMINAL, addresses, definition
from scripts.oracle_non_selection_equality import numeric
from scripts.oracle_non_selection_literal_mux_pr168 import dereference, fingerprint, residual, source_location
from scripts.oracle_non_selection_scalar_trees import circuit, expressions, truth_bits


EXPECTED = {
    "core": (2, 12, "a4daa96f47e5535ef6f4a39ead246d27bc4826ed0bc7165cffb3397b94c8a677",
             160, "84e9df855388b8686373b34d7b21b59833cb53a9f3adff79119cf0e9871c148f"),
    "alu": (0, 0, "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945",
            15, "3bef3cf0220adefffb3e11bd2555775c5d698f87dae2232036e257750a391f74"),
}


def scope(node):
    lhs, rhs = node["left"], node["right"]
    if lhs["kind"] != "NamedValue" or rhs["kind"] != "ConditionalOp" or not NOMINAL.fullmatch(lhs["type"]):
        return None
    conditions = rhs["conditions"]
    if len(conditions) != 1 or set(conditions[0]) != {"expr"}:
        return None
    if not all(rhs[k]["kind"] == "NamedValue" for k in ("left", "right")):
        return None
    code = circuit(conditions[0]["expr"])
    return code if isinstance(code, tuple) else None


def verify(design, report, rows, ast):
    types = addresses(ast)
    eligible = {}
    for row in rows:
        node = dereference(ast, row["ast_path"])
        if (code := scope(node)) is not None:
            eligible[row["ast_path"]] = row, node, code
    refused, known, resolved = Counter(), [], set()
    fixture = {}
    valuations = 0
    for row in report["items"]:
        path = row["ast_path"]
        receipt, node, code = eligible.pop(path)
        assert receipt == {k: v for k, v in row.items() if k not in ("reason", "candidate")}
        assert ("candidate" in row) != ("reason" in row)
        if "reason" in row:
            refused[row["reason"]] += 1
            continue
        model, owner = row["candidate"], row["instance"]
        lhs, rhs = node["left"], node["right"]
        enum, name = definition(types, lhs["type"])
        assert definition(types, rhs["type"]) == (enum, name)
        base = enum["baseType"]
        width = 1 if base == "logic" else int(base.split("[")[1].split(":")[0]) + 1
        target = lhs["symbol"].split(" ", 1)[1]
        assert model["target"] == {"signal": owner + "." + target, "bits_lsb_first": list(range(width))}
        assert model["enum_type"] == name and dereference(ast, model["enum_declaration_ast_path"]) is enum
        assert model["base_type"] == base and model["condition_rhs_path"] == "/conditions/0/expr"
        symbols = sorted({e["symbol"] for e in expressions(code) if e["kind"] == "NamedValue"},
                         key=lambda k: k.split(" ", 1)[1])
        names = [s.split(" ", 1)[1] for s in symbols]
        count, bits = truth_bits(code, symbols)
        guard = model["guard"]
        assert guard["inputs"] == [{"signal": owner + "." + n, "type": "logic", "bits_lsb_first": [0]} for n in names]
        assert guard["output_by_input_mask"] == f"{int(bits, 16):0{count}b}"[::-1]
        condition = rhs["conditions"][0]["expr"]
        assert len(guard["postfix"]) == sum(1 for _ in expressions(code))
        for instruction in guard["postfix"]:
            expr = dereference(condition, instruction["rhs_path"])
            if "operator" in instruction:
                assert expr["op"] == instruction["operator"]
            else:
                assert instruction["signal"] == owner + "." + expr["symbol"].split(" ", 1)[1]
        choices = []
        for side, label in (("left", "when_true"), ("right", "when_false")):
            expr, part = rhs[side], model[label]
            assert definition(types, expr["type"]) == (enum, name)
            addr, member = expr["symbol"].split(" ", 1)
            declaration = types[addr]
            assert declaration is dereference(ast, part["enum_member_ast_path"]) and declaration in enum["members"]
            value = numeric(declaration["value"])
            assert part["member"] == member == declaration["name"] and part["value"] == value
            choices.append([member, value])
        assert model["result_by_input_mask"] == [choices[0 if (int(bits, 16) >> i) & 1 else 1][1] for i in range(count)]
        assert model["guard_feasibility"] == model["functional_influence"] == "not_proven"
        known.append([path, owner, row["context"], target, names, bits, *choices, name, width, node["isNonBlocking"]])
        resolved.add(path)
        fixture[source_location(row)[1]] = (target, names, count)
        valuations += count
    assert not eligible and not report["historical_graph_promoted"] and report["new_historical_edges"] == 0
    assert report["counts"] == {"sites": len(known) + sum(refused.values()), "admitted": len(known),
                               "refused": sum(refused.values()), "valuations": valuations,
                               "refusals_by_reason": dict(refused)}
    remaining = residual([row for row in rows if row["ast_path"] not in resolved])
    if design == "fixture":
        assert fixture == {10: ("short_o", ["b", "select_i"], 4),
                           11: ("long_o", ["b", "busy", "select_i"], 8)}, (fixture, refused)
        assert refused == {"unsupported_composed_enum_guard_context": 1}
    else:
        actual = (len(known), valuations, fingerprint(known), remaining["sites"], remaining["path_instance_sha256"])
        assert actual == EXPECTED[design] and not refused, (actual, refused)
    return remaining, valuations
