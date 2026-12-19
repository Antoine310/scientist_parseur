from copy import deepcopy

import pytest

from rtlprep.extended_priority import FixedRead
from scripts.h20_check import isolated
from scripts.h20_comparison import check_rows, contexts, question
from scripts.h20_keys import VECTORS, key
from scripts.h20_trials import BODIES, source


@pytest.mark.parametrize("family", BODIES)
def test_paired_contrast(tmp_path, family):
    assert any(key(family, 0, v)[0] != key(family, 1, v)[0] for v in VECTORS)
    pytest.importorskip("pyslang")
    for flip in (0, 1):
        text = source(family, flip)
        row, other = isolated(tmp_path, text, "trial", "trial.sv", compiler=FixedRead)["items"]
        assert row["slot"] != other["slot"]
        panel = contexts(text, row)
        assert panel["A"].startswith(panel["B"]+"\n")
        assert "monitor =" in panel["A"] and "monitor =" not in panel["B"]+panel["R"]
        assert all(question().count(f"0x{v:02X}") == 1 for v in VECTORS)
        if family == "wild":
            assert panel["R"].endswith(panel["B"]) and "ligne =" not in panel["R"]
            assert row["status"] == "refused" and "rule" not in row
        else:
            assert "ligne =" in panel["R"] and row["status"] == "compiled"
            bad = deepcopy(row)
            for write in bad["rule"]["writes"].values():
                write["span"][0][1] = 2
            with pytest.raises(ValueError, match="source anchor"):
                contexts(text, bad)


@pytest.mark.parametrize("shape,bit", [("[0:3]", "1"), ("[3:0]", "4"), ("[4:1]", "1"),
                                        ("[3:0]", "2'bx1"), ("[1:0][1:0]", "0")])
def test_unqualified_read(tmp_path, shape, bit):
    pytest.importorskip("pyslang")
    text = f"module trial(input logic {shape} d, output logic y); always_comb y=d[{bit}]; endmodule"
    if bit in ("4", "2'bx1"):
        with pytest.raises(ValueError, match="Slang refused strict elaboration"):
            isolated(tmp_path, text, "trial", "trial.sv", compiler=FixedRead)
        return
    row, = isolated(tmp_path, text, "trial", "trial.sv", compiler=FixedRead)["items"]
    assert row["status"] == "refused" and "rule" not in row


def test_line_or_value_mutation_rejected():
    rows = []
    for i in range(256):
        y, line = key("order", 0, i)
        rows.append(f"row {i} {y} {y} {line}")
    check_rows("\n".join(rows), "order", 0, True)
    for wrong in ("row 0 0 0 6", "row 0 0 1 5", "row 0 x 0 5", rows[1], ""):
        with pytest.raises(ValueError):
            check_rows("\n".join([wrong]+rows[1:]), "order", 0, True)
