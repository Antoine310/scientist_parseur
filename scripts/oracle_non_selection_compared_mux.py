"""Corpus oracle for compared muxes derived before implementation."""
from collections import Counter

from scripts.oracle_non_selection_equality import check_model, compare_scope, declarations, numeric
from scripts.oracle_non_selection_literal_mux_pr168 import dereference, fingerprint, residual, source_location


ALU = {
    ("cv32e40p_alu.sv", 436): ("minmax_b", "Equality", "operator_i", ("ALU_ABS", 20, 7), 7,
                              "adder_result", "operand_b_i", 32, False),
}
CORE = {
    **ALU,
    ("cv32e40p_core.sv", 361): ("m_exc_vec_pc_mux_id", "Equality", "mtvec_mode", 0, 2, 0, "exc_cause", 5, False),
    ("cv32e40p_core.sv", 362): ("u_exc_vec_pc_mux_id", "Equality", "utvec_mode", 0, 2, 0, "exc_cause", 5, False),
    ("cv32e40p_id_stage.sv", 679): ("alu_operand_b", "Equality", "scalar_replication", 1, 1,
                                   "operand_b_vec", "operand_b", 32, False),
    ("cv32e40p_id_stage.sv", 724): ("alu_operand_c", "Equality", "scalar_replication_c", 1, 1,
                                   "operand_c_vec", "operand_c", 32, False),
    **{("cv32e40p_controller.sv", line): ("trap_addr_mux_o", "Equality", "current_priv_lvl_i",
                                        ("PRIV_LVL_U", 0, 2), 2, ("TRAP_USER", 1, 2), ("TRAP_MACHINE", 0, 2), 2, False)
       for line in (421, 522, 754, 981)},
    ("cv32e40p_load_store_unit.sv", 316): ("data_rdata_ex_o", "Equality", "resp_valid", 1, 1,
                                           "data_rdata_ext", "rdata_q", 32, False),
    ("cv32e40p_load_store_unit.sv", 384): ("lsu_ready_wb_o", "Equality", "cnt_q", 0, 2, 1, "resp_valid", 1, False),
}
EXPECTED = {
    "core": (CORE, "18030f2ebbf758742b78f05252d571ff7f7d161a6a63de424027e1e444cff600",
             233, "3ac3e36b66b843111db57a10741c96a33e944f72948d2ec7ba9f3b26f241961b"),
    "alu": (ALU, "785dc041c39929d17445a62adae498c915c3a6716d44eaf5f0ce6093d9afa12c",
            24, "c525abc7013fbc78a0f714fb37f319e4d186f51fc460b4316e62780dad7ef706"),
}


def scope(expression):
    if expression["kind"] != "ConditionalOp":
        return False
    conditions = expression["conditions"]
    if len(conditions) != 1 or set(conditions[0]) != {"expr"} or not compare_scope(conditions[0]["expr"]):
        return False
    for side in ("left", "right"):
        leaf = expression[side]
        if leaf["kind"] == "Conversion":
            if leaf["operand"]["kind"] != "IntegerLiteral":
                return False
        elif leaf["kind"] not in ("NamedValue", "IntegerLiteral"):
            return False
    return True


def check_arm(expr, model, declared, owner, width):
    if expr["kind"] == "NamedValue" and expr["symbol"] not in declared:
        name = expr["symbol"].split(" ", 1)[1]
        assert model["signal"] == owner + "." + name
        assert model["bits_lsb_first"] == list(range(width))
        return name
    if expr["kind"] == "NamedValue":
        declaration, = declared[expr["symbol"]]
        assert declaration["kind"] == "Parameter" and declaration["isLocal"] is True
        value = numeric(declaration["value"])
        assert model["parameter"] == declaration["name"]
        descriptor = (declaration["name"], value, width)
    else:
        value = numeric(expr.get("operand", expr)["value"])
        descriptor = value
    assert model["constant"] == value
    assert model["bits_lsb_first"] == [(value >> i) & 1 for i in range(width)]
    return descriptor


def verify(design, report, rows, ast):
    declared = declarations(ast)
    eligible = {r["ast_path"]: r for r in rows if scope(dereference(ast, r["non_conversion_ast_path"]))}
    known, refused, paths = {}, Counter(), set()
    normalized = []
    coordinate_pairs = outputs = comparisons = 0
    for record in report["items"]:
        path = record["ast_path"]
        original = eligible.pop(path)
        assert original == {k: v for k, v in record.items() if k not in ("reason", "candidate")}
        assert ("candidate" in record) != ("reason" in record)
        if "reason" in record:
            refused[record["reason"]] += 1
            continue
        node = dereference(ast, path)
        lhs, rhs = node["left"], node["right"]
        cond = rhs["conditions"][0]["expr"]
        target = lhs["symbol"].split(" ", 1)[1]
        width = 1 if lhs["type"] == "logic" else int(lhs["type"].split("[")[1].split(":")[0]) + 1
        model, owner = record["candidate"], record["instance"]
        assert model["target"] == {"signal": owner + "." + target, "type": lhs["type"],
                                    "bits_lsb_first": list(range(width))}
        assert model["condition_rhs_path"] == "/conditions/0/expr"
        operands, cond_width, tried = check_model(ast, declared, owner, cond, model["condition"])
        coordinate_pairs += cond_width
        comparisons += tried
        arms = [check_arm(rhs[side], model[role], declared, owner, width)
                for side, role in (("left", "when_true"), ("right", "when_false"))]
        assert len(model["coordinates"]) == width
        for bit, coordinate in enumerate(model["coordinates"]):
            assert coordinate["target_bit"] == bit
            for role, value in zip(("when_true", "when_false"), arms):
                number = value[1] if isinstance(value, tuple) else value
                expected = {"literal_bit": (number >> bit) & 1} if isinstance(number, int) else {"source_bit": bit}
                assert coordinate[role] == expected
        site = source_location(record)
        assert site not in known
        item = (target, cond["op"], *operands, cond_width, *arms, width, node["isNonBlocking"])
        known[site] = item
        normalized.append([path, owner, *item])
        outputs += width
        paths.add(path)
    assert not eligible and not report["historical_graph_promoted"] and report["new_historical_edges"] == 0
    assert report["counts"] == {"sites": len(known) + sum(refused.values()), "admitted": len(known),
                               "refused": sum(refused.values()), "output_coordinates": outputs,
                               "condition_coordinate_pairs": coordinate_pairs, "refusals_by_reason": dict(refused)}
    remaining = residual([row for row in rows if row["ast_path"] not in paths])
    if design == "fixture":
        assert {k[1]: v for k, v in known.items()} == {
            16: ("signal_o", "Equality", "a", "b", 2, "x", "y", 4, False),
            17: ("literal_o", "Inequality", "a", 2, 2, 3, "x", 4, False),
            18: ("package_o", "Equality", "state_q", ("ON", 3, 2), 2,
                 ("PICK_ON", 9, 4), ("PICK_OFF", 5, 4), 4, False),
        }, (known, refused)
        assert refused == {"unsupported_compared_mux_context": 1}
    else:
        expected, digest, count, residual_digest = EXPECTED[design]
        assert known == expected and not refused, (known, refused)
        assert fingerprint(normalized) == digest
        assert remaining == {"sites": count, "path_instance_sha256": residual_digest}
    return remaining, comparisons
