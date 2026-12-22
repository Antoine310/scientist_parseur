"""Directed standalone simulation of the unedited CVA6 controller process."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile

from rtlprep.census_query import file_sha
from rtlprep.signal_context import SignalContext


def probe(root, snapshot, checksum):
    page = SignalContext(snapshot, checksum).query("dcache_flush_ctrl_cache", detail=True)
    name = "core/controller.sv"
    source = root/name
    assert file_sha(source) == page["checksums"][name]
    sites = page["facts"]["cva6.controller_i"]
    assert sorted(w["span"][0][1] for w in sites.values()) == [269, 274]
    for w in sites.values():
        timing = w["timing"]
        assert timing["status"] == "edge_nba_if_reached"
        a, b = timing["span"]
        assert (a[1], b[1]) == (265, 276) and page["files"][str(a[0])] == name
    block = b"".join(source.read_bytes().splitlines(keepends=True)[264:276])
    top = b"""module probe;
logic clk_i=0, rst_ni=1, flush_dcache=1, flush_dcache_o;
logic fence_active_q, fence_i_active_q, fence_active_d=0, fence_i_active_d=0;
""" + block + b"""
task check(input logic expected);
  #1;
  if (flush_dcache_o !== expected) $fatal(1, "unexpected flush");
endtask
initial begin
  #1 rst_ni=0; check(0);
  rst_ni=1; check(0);
  clk_i=1; check(1);
  flush_dcache=0; check(1);
  clk_i=0; check(1);
  clk_i=1; check(0);
  clk_i=0; flush_dcache=1; check(0);
  clk_i=1; check(1);
  rst_ni=0; check(0);
  $display("PASS 9 samples");
end
endmodule
"""
    with tempfile.TemporaryDirectory() as work:
        Path(work, "probe.sv").write_bytes(top)
        subprocess.run(["iverilog", "-g2012", "-s", "probe", "-o", "sim", "probe.sv"],
                       check=True, cwd=work, timeout=30)
        result = subprocess.check_output(["vvp", "sim"], cwd=work, timeout=30)
        assert result.strip() == b"PASS 9 samples"
        print(sha256(block).hexdigest(), result.decode().strip())


if __name__ == "__main__":
    probe(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
