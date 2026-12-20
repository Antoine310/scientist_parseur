import pytest

from scripts.h20_trials import source
from scripts.h29_reference import PILOT_END, group, upward


@pytest.mark.parametrize("name,bucket", [("lsu2", "lsu"), ("sram0", "sram"), ("mux0", "mux0"),
                                         ("core/ex_stage.sv", "core/ex_stage.sv")])
def test_whole_file_unit(name, bucket):
    assert group(name) == bucket


def test_upward_compound_and_arms():
    pytest.importorskip("pyslang")
    code = b"always_comb begin\n if(x) y &= a;\n else y ^= b;\nend\n"
    rows = upward(code, 1, 4)
    assert [(r[0], r[1], r[2], r[-1][0][:2]) for r in rows] == [
        ([2, 10], ["y"], "&=", [[2, 2], "then"]), ([3, 9], ["y"], "^=", [[2, 2], "else"])]
    with pytest.raises(ValueError):
        upward(code, 1, 3)


@pytest.mark.parametrize("family,last", PILOT_END.items())
def test_other_writer_present(family, last):
    pytest.importorskip("pyslang")
    for flip in range(2):
        text = source(family, flip).encode()
        main = upward(text, 4, last)
        assert [r[1] for r in main].count(["y"]) == {"mux": 3, "order": 3, "state": 1, "wild": 2}[family]
        other, = upward(text, last+1, last+3)
        assert other[0][0] == last+2 and other[1] == ["monitor"]
