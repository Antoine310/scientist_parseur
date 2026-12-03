import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.non_selection_resize_candidates import expand


def example(source_type, target_type):
    lhs = {"kind": "NamedValue", "type": target_type, "symbol": "1 target"}
    leaf = {"kind": "NamedValue", "type": source_type, "symbol": "2 source"}
    rhs = {"kind": "Conversion", "type": target_type, "operand": leaf}
    return {"kind": "Assignment", "type": target_type, "left": lhs, "right": rhs, "isNonBlocking": True}


def analyze(node, context="AlwaysFF"):
    leaf = node["right"]["operand"]
    return expand(node, context, lambda e: {"1 target": "top.target", "2 source": "top.source"}.get(e["symbol"]),
                  {"top.target": node["left"]["type"], "top.source": leaf["type"]})


@pytest.mark.parametrize("stype, dtype, mode, pairs, zeros", [
    ("logic[6:4]", "logic[14:10]", "zero_extend", [(10, 4), (11, 5), (12, 6)], [13, 14]),
    ("logic signed[6:4]", "logic signed[14:10]", "sign_extend",
     [(10, 4), (11, 5), (12, 6), (13, 6), (14, 6)], []),
    ("logic[6:4]", "logic[10:9]", "truncate_msb", [(9, 4), (10, 5)], []),
])
def test_named_position_map(stype, dtype, mode, pairs, zeros):
    result = analyze(example(stype, dtype))
    assert result["mode"] == mode and result["nonblocking"]
    assert [(row["target_bit"], row["source_bit"]) for row in result["pairs"]] == pairs
    assert result["zero_fill_bits"] == zeros


def test_signedness_mismatch_in_widening_is_refused():
    with pytest.raises(Unsupported, match="conversion_extension_signedness_ambiguous"):
        analyze(example("logic signed[6:4]", "logic[14:10]"))


@pytest.mark.parametrize("dest, expected", [("logic[5:0]", ["1", "0", "1", "0", "0", "0"]),
                                           ("logic[1:0]", ["1", "0"])])
def test_literal_width_combines_unsigned_extension_or_truncation_with_state_conversion(dest, expected):
    node = example("bit[2:0]", dest)
    node["right"]["operand"] = {"kind": "IntegerLiteral", "type": "bit[2:0]", "value": "3'd5"}
    assert analyze(node)["values_lsb_first"] == expected


def test_bad_folded_literal_is_refused():
    node = example("bit[2:0]", "logic[5:0]")
    node["right"]["operand"] = {"kind": "IntegerLiteral", "type": "bit[2:0]", "value": "3'd5"}
    node["right"]["constant"] = "6'd3"
    with pytest.raises(Unsupported, match="resize_literal_tag_disagreement"):
        analyze(node)


def test_same_width_with_different_declared_indices_is_refused():
    with pytest.raises(Unsupported, match="no_width_change"):
        analyze(example("logic[6:4]", "logic[2:0]"))
