"""Independent enum transfer oracle using the declaration tree and frozen residual."""
from collections import Counter
import re

from scripts.oracle_non_selection_equality import numeric
from scripts.oracle_non_selection_literal_mux_pr168 import dereference, fingerprint, residual, source_location


EXPECTED = {
    "core": (32, 4, 73, 8, "d70fe5104e848969a7f5f946167f382a7042d6bb0c2b9d24bbf7e2fb65578c83",
             185, "e62f0539d8f4ca8bbfa5fef12724fa23dab443b484b2e95653d33b80449e12a7"),
    "alu": (2, 0, 4, 0, "56d1ddbdd8e9ebe3adcf032d06fb712b0451fa87cb790883f75e1ed21da4b49e",
            16, "319b9ca320eb0024467386df471e635e9d509a3c5f90964fefd6b9bfc679a66b"),
}
NOMINAL = re.compile(r"[0-9]+ \S+(?:::|\.e\$)\S+")


def addresses(ast):
    result = {}
    todo = [ast]
    while todo:
        node = todo.pop()
        if isinstance(node, dict):
            if node.get("kind") in ("EnumType", "TypeAlias", "EnumValue"):
                addr = str(node["addr"])
                assert addr not in result
                result[addr] = node
            todo.extend(x for x in node.values() if isinstance(x, (dict, list)))
        elif isinstance(node, list):
            todo.extend(node)
    return result


def definition(types, typ):
    addr, name = typ.split(" ", 1)
    decl = types[addr]
    if decl["kind"] == "TypeAlias":
        target_addr, target_name = decl["target"].split(" ", 1)
        assert target_name == name
        decl = types[target_addr]
    assert decl["kind"] == "EnumType"
    return decl, name


def verify(design, report, rows, ast):
    types = addresses(ast)
    eligible = {}
    for row in rows:
        n = dereference(ast, row["ast_path"])
        if n["left"]["kind"] == n["right"]["kind"] == "NamedValue" and NOMINAL.fullmatch(n["left"]["type"]):
            eligible[row["ast_path"]] = row
    admitted, refused, paths = [], Counter(), set()
    fixtures = {}
    pairs = values = checks = 0
    for row in report["items"]:
        path = row["ast_path"]
        original = eligible.pop(path)
        assert original == {k: v for k, v in row.items() if k not in ("reason", "candidate")}
        assert ("candidate" in row) != ("reason" in row)
        if "reason" in row:
            refused[row["reason"]] += 1
            continue
        node = dereference(ast, path)
        lhs, rhs = node["left"], node["right"]
        owner = row["instance"]
        target = lhs["symbol"].split(" ", 1)[1]
        enum, name = definition(types, lhs["type"])
        assert definition(types, rhs["type"]) == (enum, name)
        base = enum["baseType"]
        width = 1 if base == "logic" else int(base.split("[")[1].split(":")[0]) + 1
        model, positions = row["candidate"], list(range(width))
        assert dereference(ast, model["enum_declaration_ast_path"]) is enum
        assert model["base_type"] == enum["baseType"] and model["enum_type"] == name
        assert model["target"] == {"signal": owner + "." + target, "bits_lsb_first": positions}
        assert model["nonblocking"] is node["isNonBlocking"]
        assert model["guard_feasibility"] == model["functional_influence"] == "not_proven"
        addr, src = rhs["symbol"].split(" ", 1)
        enum_value = types.get(addr)
        if enum_value is not None and enum_value["kind"] == "EnumValue":
            assert dereference(ast, model["source"]["enum_member_ast_path"]) is enum_value
            assert enum_value in enum["members"] and enum_value["name"] == src == model["source"]["member"]
            value = numeric(enum_value["value"])
            assert value == model["source"]["value"]
            assert model["coordinates"] == [{"target_bit": bit, "literal_bit": (value >> bit) & 1}
                                              for bit in positions]
            descriptor = [src, value]
            values += width
            checks += 1
        else:
            assert model["source"] == {"signal": owner + "." + src, "bits_lsb_first": positions}
            assert model["coordinates"] == [{"target_bit": bit, "source_bit": bit} for bit in positions]
            for word in sorted({0, (1 << width) - 1, *(1 << i for i in positions)}):
                observed = sum(((word >> m["source_bit"]) & 1) << m["target_bit"] for m in model["coordinates"])
                assert observed == word
                checks += 1
            descriptor = src
            pairs += width
        admitted.append([path, owner, row["context"], target, descriptor, name, width, node["isNonBlocking"]])
        paths.add(path)
        fixtures[source_location(row)[1]] = (target, descriptor, width, node["isNonBlocking"])
    assert not eligible and not report["historical_graph_promoted"] and report["new_historical_edges"] == 0
    assert report["counts"] == {"sites": len(paths) + sum(refused.values()), "admitted": len(paths),
                               "refused": sum(refused.values()), "source_target_pairs": pairs,
                               "literal_coordinates": values, "refusals_by_reason": dict(refused)}
    remaining = residual([row for row in rows if row["ast_path"] not in paths])
    if design == "fixture":
        assert fixtures == {
            17: ("copy_o", "coded", 3, False), 18: ("stable_o", ["GO", 5], 3, False),
            19: ("sampled_o", "coded", 3, True), 20: ("scalar_a", ["HI", 1], 1, False),
            21: ("scalar_b", "scalar_a", 1, False),
        }, (fixtures, refused)
        assert refused == {"unproven_enum_type": 1}
    else:
        actual = (len(admitted), sum(refused.values()), pairs, values, fingerprint(admitted),
                  remaining["sites"], remaining["path_instance_sha256"])
        assert actual == EXPECTED[design], (actual, refused)
    return remaining, checks
