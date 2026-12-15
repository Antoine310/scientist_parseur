import pytest

from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.native_processes import processes
from rtlprep.native_spans import project, assignment
from scripts.check_rq_native_processes import verify


def test_process_membership(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_text("""module top(input logic a, clk, rst_n, output logic y, output wire b);
assign b = a;
always_ff @(posedge clk or negedge rst_n) begin
  if (!rst_n) y <= 0;
  else y <= b;
end
endmodule
""")
    design = Design(tmp_path / "design.json", "top", (src,), (), ())
    native = census(design, tmp_path)
    writes = project(design, tmp_path, native, ["assignment"], assignment, "fixture")
    result = processes(design, tmp_path, native)
    assert verify(result, native, writes) == dict(unlinked_assignment=1, linked_assignment=2,
                                                 physical_assignment=2, linked_signal_event=2,
                                                 physical_signal_event=2)
    proc, clk, reset = result["items"]["top"]
    assert proc["procedure"] == "AlwaysFF" and [clk["edge"], reset["edge"]] == ["PosEdge", "NegEdge"]
    clk["span"][0][1] = 1
    with pytest.raises(AssertionError):
        verify(result, native, writes)
