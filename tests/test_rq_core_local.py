import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.rq_core_local import fragment, iteration_facts, packed_alias
from rtlprep.rq_enrichment import binary_origins, type_record


def test_span_is_byte_addressed_bounded_and_exclusive():
    lines = {"x.sv": ["éXYZ".encode(), b"ab;"]}
    src = dict(file="x.sv", line=1, column=3)
    node = dict(source_file_start="rtl/x.sv", source_file_end="rtl/x.sv",
                source_line_start=1, source_column_start=3, source_line_end=2, source_column_end=3)
    assert fragment(lines, src, node)["text"] == "XYZ\nab"
    node.update(source_line_end=1, source_column_end=5)
    assert fragment(lines, src, node)["text"] == "XY"
    node["source_file_end"] = "other.sv"
    assert fragment(lines, src, node) is None
    assert fragment(lines, src, {}) is None


def test_packed_alias_order_and_rejections():
    result = packed_alias("struct packed{logic[0:2][3:0] a;bit b;}m.s$1")
    assert result["fields"] == {"b": dict(width=1, offset=0), "a": dict(width=12, offset=1)}
    for raw in ("logic a;bit a;", "logic$[1:0] a;", "unknown a;"):
        with pytest.raises(Unsupported):
            packed_alias("struct packed{" + raw + "}m.s$1")


def test_iteration_start_and_repeated_values():
    sym = {"symbol": "42 i"}
    loop = dict(loopVariable="42 i", initialExpression={"constant": "1"},
                stopExpression=dict(op="LessThan", left=sym),
                iterExpression=dict(op="Postincrement", operand=sym), members=[
                    dict(kind="GenerateBlock", branchKind="LoopIteration", isUninstantiated=False,
                         members=[dict(kind="Parameter", type="integer", name="i", isLocal=True,
                                       isPort=False, value=str(i))]) for i in [1, 2]])
    assert iteration_facts(loop)["1"]["value"] == 2
    loop["members"][1]["members"][0]["value"] = "1"
    with pytest.raises(Unsupported):
        iteration_facts(loop)


def test_extension_oracle_on_all_three_bit_words():
    for sign in ("", " signed"):
        src = type_record("logic" + sign + "[2:0]")
        for width in (2, 3, 5):
            dst = type_record(f"bit{sign}[{width-1}:0]")
            mapping = binary_origins(dict(source=src, destination=dst))["lsb_first"]
            for x in range(8):
                out = sum(((x >> b) & 1) << i for i, b in enumerate(mapping) if b is not None)
                assert out == (x-8 if sign and x >= 4 else x) % (1 << width)
    assert binary_origins(dict(source=src, destination=type_record("logic[4:0]"))) == {
        "refusal": "ambiguous_extension"}
