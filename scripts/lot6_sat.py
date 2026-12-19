"""Generate two local certificates. No edits to the pinned source trees."""
from hashlib import sha256
from pathlib import Path
import subprocess

from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from rtlprep.raw_anchors import source_bytes
from scripts.lot4_check import execute
from scripts.lot5_controls import CVXIF_SHA, OBI_SHA


def harness(stem: str, rtl: str, mutant: bool) -> str:
    if stem == "cva6-rv64":
        lines = rtl.splitlines()
        # The independent truth table was frozen before this projection.
        seen = "register_valid_o" if mutant else "commit_valid_o"
        return f"""module check(input valid_i, flush_i, issue_ready_i, output ok);
    wire register_valid_o, commit_valid_o;
    logic issue_valid_o;
    {lines[42]}
    always_comb begin
      {lines[47]}
    end
    {lines[60]}
    logic [2:0] expected;
    always_comb case ({{valid_i,flush_i,issue_ready_i}})
      3'b100: expected = 3'b110;
      3'b101: expected = 3'b111;
      default: expected = 3'b000;
    endcase
    assign ok = {{issue_valid_o,register_valid_o,{seen}}} == expected;
endmodule
"""
    require(stem == "cv32e40p", "unknown profile")
    # Leave all the module inputs symbolic. The negative control swaps address bits.
    addr = "{address[31:2],address[0],address[1]}" if mutant else "address"
    return rtl + f"""
module check(input clk, rst_n, valid, grant, we, input [31:0] addr, data, rdata,
             input [3:0] be, input [5:0] atop, input rvalid, err, output ok);
    wire req, ready;
    wire [31:0] address;
    cv32e40p_obi_interface #(.TRANS_STABLE(1)) dut(
      .clk(clk), .rst_n(rst_n), .trans_valid_i(valid), .trans_addr_i(addr),
      .trans_we_i(we), .trans_be_i(be), .trans_wdata_i(data), .trans_atop_i(atop),
      .obi_gnt_i(grant), .obi_rdata_i(rdata), .obi_rvalid_i(rvalid), .obi_err_i(err),
      .trans_ready_o(ready), .obi_req_o(req), .obi_addr_o(address));
    assign ok = (req == valid) && (ready == grant) && ({addr} == addr);
endmodule
"""


def prove(stem: str, root: Path, claim: dict, out: Path) -> dict:
    out.mkdir()
    digest = CVXIF_SHA if stem == "cva6-rv64" else OBI_SHA
    source = source_bytes(root, claim["file"], digest).decode()
    version = subprocess.check_output(["yosys", "-V"], text=True, timeout=10).split(" (")[0]
    require(version == "Yosys 0.71+50", "Yosys version")
    inputs = {}
    for mutant in (False, True):
        label = "negative" if mutant else "positive"
        path = out / (label + ".sv")
        path.write_text(harness(stem, source, mutant))
        inputs[label] = sha256(path.read_bytes()).hexdigest()
        option = "-falsify" if mutant else "-verify"
        cmd = (f"read_verilog -sv {path.name}; prep -top check -flatten; "
               f"sat {option} -prove ok 1 -show-inputs")
        execute(out, label, ["yosys", "-p", cmd],
                "model found: FAIL!" if mutant else "no model found: SUCCESS!")
    return dict(tool=version, source_sha256=digest, harness_sha256=inputs,
                claim_sha256=sha256(encode(claim)).hexdigest(), method="binary combinational SAT",
                verdict="proved locally", negative_control="refuted", excludes=["X/Z", "CPU reachability"])
