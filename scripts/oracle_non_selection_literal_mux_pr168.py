"""Independent corpus oracle frozen from the certified PR167 member archive."""

from collections import Counter
import hashlib
import json
from pathlib import Path


ALU = {
    ("cv32e40p_alu.sv", 891): ("div_shift_int", "ff_no_one", 31, "clb_result", 6),
    ("cv32e40p_alu_div.sv", 108): ("AddTmp_D", "LoadEn_S", 0, "AReg_DP", 32),
}
CORE = {
    **ALU,
    ("cv32e40p_sleep_unit.sv", 103): ("fetch_enable_d", "fetch_enable_i", 1, "fetch_enable_q", 1),
    ("cv32e40p_id_stage.sv", 642): ("imm_b", "is_compressed_i", 2, 4, 32),
    ("cv32e40p_decoder.sv", 2997): ("alu_en_o", "deassert_we_i", 0, "alu_en", 1),
    ("cv32e40p_decoder.sv", 2998): ("mult_int_en_o", "deassert_we_i", 0, "mult_int_en", 1),
    ("cv32e40p_decoder.sv", 2999): ("mult_dot_en_o", "deassert_we_i", 0, "mult_dot_en", 1),
    ("cv32e40p_decoder.sv", 3000): ("apu_en_o", "deassert_we_i", 0, "apu_en", 1),
    ("cv32e40p_decoder.sv", 3001): ("regfile_mem_we_o", "deassert_we_i", 0, "regfile_mem_we", 1),
    ("cv32e40p_decoder.sv", 3002): ("regfile_alu_we_o", "deassert_we_i", 0, "regfile_alu_we", 1),
    ("cv32e40p_decoder.sv", 3003): ("data_req_o", "deassert_we_i", 0, "data_req", 1),
    ("cv32e40p_decoder.sv", 3004): ("hwlp_we_o", "deassert_we_i", 0, "hwlp_we", 3),
}
REFUSED = {
    ("cv32e40p_decoder.sv", 2726): "literal_mux_type_disagreement",
    **{("cv32e40p_controller.sv", line): "literal_mux_type_disagreement" for line in (494, 503, 726, 735)},
}
# Exact sorted path/instance fingerprints before and after the new admissions.
RESIDUES = {
    "core": ((290, "9f0555b22c9b6972e1b2488ac298ba4848e19a4e43cc348a672f19fded1795bf"),
             (278, "4f1c7b2533233e048ac9120bb5f9d9c462c6273528d1b83cd98bd1b18ffa4915")),
    "alu": ((29, "12b4fcf687dc5f8c33686f4e971bcc4aef1bfc327e8d6de49cdb690d1cd3bc6c"),
            (27, "bc32537b1dc511ef3c66c6c98843993219233263de63e43b0796bb58b7df415b")),
}
ADMITTED = {
    "core": "631c863b0887da7789dd7b555951b63923ed540769d99a0c12f8c1f31d2b6ecf",
    "alu": "04e4f802b394f8fbe4528afbeb610931c0e7a0688cd70d9bb046b87f60b74ebd",
}


def fingerprint(rows):
    serialized = json.dumps(sorted(rows), ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode()).hexdigest()


def residual(rows):
    return {"sites": len(rows),
            "path_instance_sha256": fingerprint([[r["ast_path"], r["instance"]] for r in rows])}


def dereference(ast, path):
    for part in path.split("/")[1:]:
        key = part.replace("~1", "/").replace("~0", "~")
        ast = ast[int(key)] if isinstance(ast, list) else ast[key]
    return ast


def source_location(row):
    return Path(row["source"]["file"]).name, row["source"]["line"]


def branch_entry(expr, branch, owner, width):
    if expr["kind"] == "NamedValue":
        name = expr["symbol"].split(" ", 1)[1]
        assert branch["signal"] == owner + "." + name
        assert branch["type"] == expr["type"] and branch["bits_lsb_first"] == list(range(width))
        return name

    leaf = expr["operand"] if expr["kind"] == "Conversion" else expr
    raw = leaf["value"]
    if "'" in raw:
        digits = raw.split("'", 1)[1]
        value = int(digits[1:], {"b": 2, "d": 10, "h": 16, "o": 8}[digits[0].lower()])
    else:
        value = int(raw)
    assert 0 <= value < 1 << width
    assert branch["constant"] == value and branch["source_literal"] == raw
    assert branch["bits_lsb_first"] == [int(x) for x in f"{value:0{width}b}"[::-1]]
    return value


def scope(rows, ast):
    eligible = {}
    for row in rows:
        expression = dereference(ast, row["non_conversion_ast_path"])
        if expression.get("kind") != "ConditionalOp":
            continue
        conditions = expression["conditions"]
        if len(conditions) != 1 or set(conditions[0]) != {"expr"} or conditions[0]["expr"]["kind"] != "NamedValue":
            continue
        left, right = expression["left"], expression["right"]
        kinds = [expr["operand"]["kind"] if expr["kind"] == "Conversion" else expr["kind"]
                 for expr in (left, right)]
        if ("IntegerLiteral" in kinds and set(kinds) <= {"IntegerLiteral", "NamedValue"}
                and not any(e["kind"] == "Conversion" and k == "NamedValue"
                            for e, k in zip((left, right), kinds))):
            eligible[row["ast_path"]] = row
    return eligible


def verify(name, report, rows, ast):
    eligible = scope(rows, ast)
    observed, refused = {}, {}
    admitted = []
    coordinates = comparisons = 0
    for row in report["items"]:
        path = row["ast_path"]
        assert eligible.pop(path) == {k: v for k, v in row.items() if k not in ("candidate", "reason")}
        assert ("candidate" in row) != ("reason" in row)
        site = source_location(row)
        assert site not in observed and site not in refused
        if "reason" in row:
            refused[site] = row["reason"]
            continue
        node = dereference(ast, path)
        lhs, rhs = node["left"], node["right"]
        cond = rhs["conditions"][0]["expr"]
        width = 1 if lhs["type"] == "logic" else int(lhs["type"].split("[")[1].split(":")[0]) + 1
        target, select = (e["symbol"].split(" ", 1)[1] for e in (lhs, cond))
        owner, model = row["instance"], row["candidate"]
        assert model["target"] == {"signal": owner + "." + target, "type": lhs["type"],
                                    "bits_lsb_first": list(range(width))}
        assert model["select"] == {"signal": owner + "." + select, "type": "logic", "bits_lsb_first": [0]}
        assert rhs["type"] == lhs["type"] and node["isNonBlocking"] is False
        yes, no = (branch_entry(rhs[key], model[arm], owner, width)
                   for key, arm in (("left", "when_true"), ("right", "when_false")))
        assert model["model_domain"] == "defined_binary_inputs_only"
        assert model["guard_feasibility"] == model["functional_influence"] == "not_proven"
        assert model["permanent_constant"] == "not_inferred"
        lanes = model["coordinates"]
        assert len(lanes) == width
        for bit, lane in enumerate(lanes):
            assert (lane["target_bit"], lane["select_bit"]) == (bit, 0)
            for key, value in (("when_true", yes), ("when_false", no)):
                expected = {"literal_bit": (value >> bit) & 1} if isinstance(value, int) else {"source_bit": bit}
                assert lane[key] == expected
        masks = {0, (1 << width) - 1, *(1 << i for i in range(width))}
        for word in sorted(masks):
            for state in (0, 1):
                key = "when_true" if state else "when_false"
                selected = yes if state else no
                value = 0
                for lane in lanes:
                    bit = lane[key]
                    digit = bit["literal_bit"] if "literal_bit" in bit else (word >> bit["source_bit"]) & 1
                    value += digit << lane["target_bit"]
                assert value == (selected if isinstance(selected, int) else word)
                comparisons += 1
        entry = (target, select, yes, no, width)
        observed[site] = entry
        admitted.append([path, owner, *entry])
        coordinates += width
    assert not eligible
    assert report["historical_graph_promoted"] is False and report["new_historical_edges"] == 0

    expected = {
        "core": (CORE, REFUSED),
        "alu": (ALU, {}),
        "fixture": ({("non_selection_literal_mux_pr168.sv", 6): ("true_literal_o", "select_i", 9, "word_i", 4),
                     ("non_selection_literal_mux_pr168.sv", 7): ("false_literal_o", "select_i", "word_i", 6, 4),
                     ("non_selection_literal_mux_pr168.sv", 8): ("both_literal_o", "select_i", 3, 12, 4)},
                    {("non_selection_literal_mux_pr168.sv", 9): "unsupported_literal_mux_context"}),
    }
    assert (observed, refused) == expected[name], (observed, refused)
    assert report["counts"] == {"sites": len(admitted) + len(refused), "admitted": len(admitted),
                               "refused": len(refused), "output_coordinates": coordinates,
                               "refusals_by_reason": dict(Counter(refused.values()))}
    paths = {result[0] for result in admitted}
    remaining = residual([row for row in rows if row["ast_path"] not in paths])
    if name != "fixture":
        assert fingerprint(admitted) == ADMITTED[name]
        for actual, expected_residual in zip((residual(rows), remaining), RESIDUES[name]):
            count, digest = expected_residual
            assert actual == {"sites": count, "path_instance_sha256": digest}
    return remaining, comparisons
