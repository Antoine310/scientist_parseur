import pytest

from scripts.oracle_cva6_packed_origins import positional


def test_source_positions_keep_opcode_literal_and_repeated_input_separate():
    assert positional("{2'b01,{2{instr_i[12]}},riscv::OpcodeOp}", {"OpcodeOp": [1, 0]}) == [
        ("riscv", "OpcodeOp", 1), ("riscv", "OpcodeOp", 0), ("port", 12), ("port", 12),
        ("literal", 1), ("literal", 0),
    ]


def test_unmodeled_transform_and_unknown_opcode_refuse():
    with pytest.raises(AssertionError):
        positional("{~instr_i[0]}", {})
    with pytest.raises(KeyError):
        positional("{riscv::OpcodeOther}", {})
