"""Independent corpus oracle for nominal enum result multiplexers."""
from collections import Counter

from scripts.oracle_non_selection_enum_transfers import NOMINAL, addresses, definition
from scripts.oracle_non_selection_equality import numeric
from scripts.oracle_non_selection_literal_mux_pr168 import dereference, fingerprint, residual, source_location


EXPECTED = {
    "core": (13, 62, "ae4c564bc16ff853af05172253319de169b27927902d02b057e3101d0336bfa7",
             162, "3b7a2d7ad2bccd6699211e22e5eb15d05018d049d251064677ad2ba70fc85916"),
    "alu": (0, 0, "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945",
            15, "3bef3cf0220adefffb3e11bd2555775c5d698f87dae2232036e257750a391f74"),
}


def scope(node):
    lhs, rhs = node["left"], node["right"]
    if lhs["kind"] != "NamedValue" or rhs["kind"] != "ConditionalOp" or not NOMINAL.fullmatch(lhs["type"]):
        return False
    conditions = rhs["conditions"]
    return (len(conditions) == 1 and set(conditions[0]) == {"expr"}
            and all(x["kind"] == "NamedValue" for x in (conditions[0]["expr"], rhs["left"], rhs["right"])))


def verify(design, report, rows, ast):
    types = addresses(ast)
    eligible = {r["ast_path"]: r for r in rows if scope(dereference(ast, r["ast_path"]))}
    signatures, refused, paths = [], Counter(), set()
    coordinates = checks = 0
    fixture = {}
    for row in report["items"]:
        path = row["ast_path"]
        original = eligible.pop(path)
        assert original == {k: v for k, v in row.items() if k not in ("reason", "candidate")}
        assert ("candidate" in row) != ("reason" in row)
        if "reason" in row:
            refused[row["reason"]] += 1
            continue
        model, owner = row["candidate"], row["instance"]
        node = dereference(ast, path)
        lhs, rhs = node["left"], node["right"]
        cond = rhs["conditions"][0]["expr"]
        target = lhs["symbol"].split(" ", 1)[1]
        selector = cond["symbol"].split(" ", 1)[1]
        enum, name = definition(types, lhs["type"])
        assert definition(types, rhs["type"]) == (enum, name)
        base = enum["baseType"]
        width = 1 if base == "logic" else int(base.split("[")[1].split(":")[0]) + 1
        lanes = model["coordinates"]
        assert len(lanes) == width
        assert model["target"] == {"signal": owner + "." + target, "bits_lsb_first": list(range(width))}
        assert model["select"] == {"signal": owner + "." + selector, "type": "logic", "bits_lsb_first": [0]}
        assert model["enum_type"] == name and model["base_type"] == base
        assert dereference(ast, model["enum_declaration_ast_path"]) is enum
        assert model["guard_feasibility"] == model["functional_influence"] == "not_proven"
        descriptors = []
        for side, arm in (("left", "when_true"), ("right", "when_false")):
            expr, part = rhs[side], model[arm]
            assert definition(types, expr["type"]) == (enum, name)
            addr, value_name = expr["symbol"].split(" ", 1)
            member = types.get(addr)
            if member is not None and member["kind"] == "EnumValue":
                assert dereference(ast, part["enum_member_ast_path"]) is member
                assert member in enum["members"] and member["name"] == part["member"] == value_name
                value = numeric(member["value"])
                assert part["value"] == value
                descriptor = [value_name, value]
            else:
                assert part["signal"] == owner + "." + value_name
                assert part["bits_lsb_first"] == list(range(width))
                descriptor = value_name
            descriptors.append(descriptor)
            for bit, lane in enumerate(lanes):
                assert lane["target_bit"] == bit and lane["select_bit"] == 0
                expected = {"literal_bit": (descriptor[1] >> bit) & 1} if isinstance(descriptor, list) else {"source_bit": bit}
                assert lane[arm] == expected
        for arm, expected in zip(("when_true", "when_false"), descriptors):
            values = [expected[1]] if isinstance(expected, list) else sorted(
                {0, (1 << width) - 1, *(1 << i for i in range(width))})
            for value in values:
                observed = sum((lane[arm]["literal_bit"] if "literal_bit" in lane[arm]
                                else (value >> lane[arm]["source_bit"]) & 1) << lane["target_bit"] for lane in lanes)
                assert observed == value
                checks += 1
        signatures.append([path, owner, row["context"], target, selector, *descriptors, name, width, node["isNonBlocking"]])
        paths.add(path)
        coordinates += width
        fixture[source_location(row)[1]] = (target, selector, *descriptors, width)
    assert not eligible and not report["historical_graph_promoted"] and report["new_historical_edges"] == 0
    assert report["counts"] == {"sites": len(paths) + sum(refused.values()), "admitted": len(paths),
                               "refused": sum(refused.values()), "output_coordinates": coordinates,
                               "refusals_by_reason": dict(refused)}
    remaining = residual([row for row in rows if row["ast_path"] not in paths])
    if design == "fixture":
        assert fixture == {
            11: ("coded", "alternate_i", ["STOP", 6], ["GO", 5], 3),
            12: ("constant_o", "select_i", ["GO", 5], ["IDLE", 1], 3),
            13: ("mixed_o", "select_i", ["IDLE", 1], "coded", 3),
        }, (fixture, refused)
        assert refused == {"unsupported_enum_mux_context": 1}
    else:
        actual = (len(paths), coordinates, fingerprint(signatures), remaining["sites"], remaining["path_instance_sha256"])
        assert actual == EXPECTED[design] and not refused, (actual, refused)
    return remaining, checks
