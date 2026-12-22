from copy import deepcopy
import pytest

from rtlprep.process_coverage import measure, reconcile
from scripts.h20_reference import reference
from test_h19_paths import fixture


@pytest.mark.parametrize("damage", ["missing", "duplicate", "moved", "outside", "count", "reason"])
def test_inventory_refuses_drift(damage):
    native = {("u", 2): ["AlwaysComb", [0, 1, 1], 1, 0, 0, False]}
    row = dict(instance="u", slot=2, inventory=deepcopy(native["u", 2]),
               writes=1, status="refused", reason="unknown")
    assert reconcile(native, [row])["counts"] == {"refused": 1}
    rows = [row]
    if damage == "missing":
        rows.clear()
    elif damage == "duplicate":
        rows.append(row)
    elif damage == "moved":
        row["inventory"][1][1] += 1
    elif damage == "outside":
        row["status"] = "outside"
    elif damage == "count":
        row["writes"] += 1
    else:
        row["reason"] = ""
    with pytest.raises(ValueError):
        reconcile(native, rows)


def test_native_mixed_processes(tmp_path):
    args = fixture(tmp_path, """module top(input logic a, clk, output logic y,z,r);
      always_comb y=a;
      always_comb case(a) 1'b0:z=a; default:z=~a; endcase
      always_ff @(posedge clk) r<=a;
    endmodule""")
    ref = reference(*args[:3], args[-1])
    summary = measure(*args, ref)["summary"]
    assert summary["counts"] == {"compiled": 1, "refused": 1, "outside": 1}
    assert summary["first_refusals"] == {"unsupported statement Case": 1}
