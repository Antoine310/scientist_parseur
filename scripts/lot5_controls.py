"""Small paired counterexamples and a native OBI observation, never CPU reachability."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from rtlprep.hierarchy_search import InstanceIndex, Source
from rtlprep.native_ledger import require
from rtlprep.raw_anchors import source_bytes

RECEIVER = """module receiver #(parameter PASS = 1)(input wire data, output wire result);
  wire mid;
  if (PASS) begin : useful
    assign mid = data;
  end else begin : cancelled
    assign mid = data ^ data;
  end
  assign result = mid;
  if (1) begin : unrelated
    wire data, noise;
    assign data = 1'b0;
    assign noise = data;
  end
endmodule
"""

TOP = """module top(input wire renamed, output wire a, b);
  receiver #(.PASS(1)) first(.data(renamed), .result(a));
  receiver #(.PASS(0)) second(.data(renamed), .result(b));
endmodule
"""

TB = """module bench;
  reg stimulus;
  wire a, b;
  top dut(stimulus, a, b);
  initial begin
    stimulus = 0; #1; $display("%b%b", a, b);
    stimulus = 1; #1; $display("%b%b", a, b);
  end
endmodule
"""

OBI = """module bench;
  reg clk = 0, rst_n = 1, grant = 0;
  reg [31:0] held, varying;
  wire [31:0] addr0, addr1;
  wire ready0, ready1, req0, req1;
  cv32e40p_obi_interface #(.TRANS_STABLE(0)) buffering(
    .clk(clk), .rst_n(rst_n), .trans_valid_i(1'b1), .trans_addr_i(varying),
    .trans_ready_o(ready0), .obi_req_o(req0), .obi_addr_o(addr0), .obi_gnt_i(grant));
  cv32e40p_obi_interface #(.TRANS_STABLE(1)) direct(
    .clk(clk), .rst_n(rst_n), .trans_valid_i(1'b1), .trans_addr_i(held),
    .trans_ready_o(ready1), .obi_req_o(req1), .obi_addr_o(addr1), .obi_gnt_i(grant));
  task observe;
    #1; $display("%h %h %b%b%b%b", addr0, addr1, ready0, ready1, req0, req1);
    #1; clk = 1; #1; clk = 0; #1;
  endtask
  integer i;
  initial begin
    #1; rst_n = 0; #1; rst_n = 1;
    for (i = 0; i < 32; i = i+1) begin
      held = ~(32'b1 << i); varying = 32'b1 << i;
      grant = 0; observe();
      varying = ~varying; observe();
      grant = 1; observe();
    end
  end
endmodule
"""

OBI_SHA = "2b0a58e5c2f758dbe5f6e8f786c547da5508ce466007517434e2f7d817b758ed"


def shadow(top: str = TOP, signal: str = "renamed") -> list:
    from pyslang import ast, syntax
    compilation = ast.Compilation()
    for text in (RECEIVER, top):
        compilation.addSyntaxTree(syntax.SyntaxTree.fromText(text))
    root, = compilation.getRoot().topInstances
    require(not any(d.isError() for d in compilation.getAllDiagnostics()), "fixture elaboration")
    sm = compilation.sourceManager

    def locate(loc):
        return sm.getLineNumber(loc), sm.getColumnNumber(loc)

    rows = []
    for name, line in (("first", 4), ("second", 6)):
        inst = root.body.find(name)
        index = InstanceIndex(inst, Source.parse(RECEIVER.encode()), locate)

        def visit(node):
            if isinstance(node, ast.GenerateBlockSymbol) and node.isUninstantiated:
                return ast.VisitAction.Skip
            if node.kind.name == "Assignment":
                index.add(len(index.edges), node, locate(node.syntax.getFirstToken().location))

        inst.body.visit(visit)
        row, = index.from_actual("top." + signal)
        require(row["lines"]["relations"] == [line] and row["lines"]["active_syntax"] == [line, 12]
                and row["lines"]["syntax"] == [4, 6, 12], "homonym or inactive branch")
        distances = dict(row["walk"]["distance"])
        require({edge.at[0]: distances[edge.slot] for edge in index.edges if edge.slot in distances}
                == {line: 1, 8: 2}, "receiver path")
        rows.append(row)
    return rows


def simulate(source: str) -> list[str]:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "bench.sv"
        path.write_text(source)
        subprocess.run(["iverilog", "-g2012", "-s", "bench", "-o", "sim", path.name],
                       cwd=tmp, check=True, timeout=20)
        return subprocess.check_output(["vvp", "sim"], cwd=tmp, timeout=20, text=True).splitlines()


CVXIF_SHA = "79577da9e81421b986255b84f5249979c5b1f3218d83ed761b564dd5821ad553"


def cvxif(root: Path) -> list[str]:
    path = "core/cvxif_issue_register_commit_if_driver.sv"
    lines = source_bytes(root, path, CVXIF_SHA).decode().splitlines()
    # Only the three scalar equations, preserving procedural vs continuous writes.
    bench = f"""module bench;
      reg valid_i, flush_i, issue_ready_i;
      logic issue_valid_o;
      wire register_valid_o, commit_valid_o;
      {lines[42]}
      always_comb begin
        {lines[47]}
      end
      {lines[60]}
      integer i;
      initial for (i = 0; i < 8; i = i+1) begin
        {{valid_i, flush_i, issue_ready_i}} = i[2:0];
        #1; $display("%b%b%b", issue_valid_o, register_valid_o, commit_valid_o);
      end
    endmodule"""
    observed = simulate(bench)
    require(observed == ["000", "000", "000", "000", "110", "111", "000", "000"],
            "CVXIF validity table")
    return observed


def validate(root: Path, cva: Path) -> dict:
    rows = shadow()
    require([r["lines"] for r in shadow(TOP.replace("renamed", "unrelated_name"), "unrelated_name")]
            == [r["lines"] for r in rows], "rename")
    design = RECEIVER + TOP + TB
    ref = simulate(design)
    mutant = simulate(design.replace("data ^ data", "data | data"))
    require(ref == ["00", "10"] and mutant == ["00", "11"], "binary projection")
    raw = source_bytes(root, "rtl/cv32e40p_obi_interface.sv", OBI_SHA)
    observed = simulate(raw.decode() + "\n" + OBI)
    expected = []
    for bit in range(32):
        address = 1 << bit
        for flags in ("1011", "0011", "0111"):
            expected.append(f"{address:08x} {0xffffffff - address:08x} {flags}")
    require(observed == expected, "OBI sampling")
    return dict(control=rows, observed=ref, mutant=mutant, obi=observed, module=OBI_SHA,
                cvxif=cvxif(cva), driver=CVXIF_SHA,
                bench=sha256(OBI.encode()).hexdigest(), fixture=sha256(design.encode()).hexdigest())


if __name__ == "__main__":
    print(json.dumps(validate(Path(sys.argv[1]), Path(sys.argv[2])), sort_keys=True))
