from collections import Counter
import pytest

from rtlprep.manifest import Design
from rtlprep.native_census import census, reconcile


def test_reconcile_requires_multiplicity():
    with pytest.raises(ValueError, match="disagree"):
        reconcile(Counter(Assignment=2), Counter(Assignment=1))


def test_native_generate_roles_and_inactive_branch(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_text("""
module child(input logic a, output wire b);
  assign b = ~a;
endmodule
module top(input logic a, output wire [1:0] b);
  if (1) begin: active
    for (genvar i=0; i<2; i++) begin: copies
      child u(a,b[i]);
    end
  end else begin: inactive
    child unused(a,b[0]);
  end
endmodule
""")
    design = Design(tmp_path / "manifest.json", "top", (src,), (), ())
    result = census(design, tmp_path)
    assert set(result["instances"]) == {"top", "top.active.copies[0].u", "top.active.copies[1].u"}
    assert result["families"]["connection"] == 4
    assert result["families"]["generate_iteration"] == 2
    assert result["families"]["assignment"] == 4
    assert result["additional_kinds"]["BinaryOp"] == 1
    assert result["total"] == sum(result["families"].values())
