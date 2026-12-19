"""Public teaching fixture using the actual lot 7 message format. No reserve access."""
import argparse
from pathlib import Path
import tempfile

from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.lot7_audit import ARMS, rebuild
from scripts.lot7_dry import prepare
from scripts.lot7_isolate import deliver

DESIGN = {
    "system.sv": """module system_top(input logic clk, rst, input logic [7:0] d,
                  output logic [5:0] y);
  logic accept;
  bridge u_gate(.request(d[0]), .stall(d[1]), .grant(accept));
  receiver u_dst(.clk(clk), .rst(rst), .load(accept),
                 .payload(d[7:2]), .value(y));
endmodule
""",
    "bridge.sv": """module bridge(input logic request, stall, output logic grant);
  assign grant = request && !stall;
endmodule
""",
    "receiver.sv": """module receiver(input logic clk, rst, load, input logic [5:0] payload,
                output logic [5:0] value);
  always_ff @(posedge clk) begin
    if (rst) value <= '0;
    else if (load) value <= payload;
  end
endmodule
""",
}
TASK = dict(question="Pourquoi la deuxième demande ne change-t-elle pas y ? Donner la trace.",
            words=[13, 23, 21, 0, 29, 39, 38, 37])


def sources(reverse_stall: bool) -> dict:
    design = DESIGN.copy()
    if reverse_stall:
        design["bridge.sv"] = design["bridge.sv"].replace("!stall", "stall")
    return design


def messages(scratch: Path, *, reverse_stall: bool = False) -> dict:
    design = sources(reverse_stall)
    index, graph = prepare(design, scratch)
    raw = deliver(design, TASK, False)
    views = dict(raw=raw, index=dict(raw, index=index), edges=dict(raw, index=index, graph=graph))
    require(tuple(encode(views[k]) for k in ARMS) == rebuild(design, TASK, False, index, graph),
            "counter-reader drift")
    return views


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("view", choices=ARMS)
    parser.add_argument("--reverse-stall", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as d:
        print(encode(messages(Path(d), reverse_stall=args.reverse_stall)[args.view]).decode("ascii"))
