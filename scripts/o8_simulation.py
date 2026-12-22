"""Directed binary observations at actual leaf inputs and outputs, no model calls."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

LANES = """module probe;
  logic clk=1, en, clear;
  logic [3:0] data, lo, hi, prev_lo, prev_hi;
  lanes dut(.*);
  initial begin
    en=1; clear=1; data=0; #1; clk=0; #1; clk=1; #1;
    for (int i=0; i<64; i++) begin
      {en,clear,data}=i[5:0]; #1;
      prev_lo=lo; prev_hi=hi;
      clk=0; #1;
      $display("OBS lanes.a %0d %0d %0d %0d %0d",en,clear,data,prev_lo,lo);
      $display("OBS lanes.b %0d %0d %0d %0d %0d",en,clear,data,prev_hi,hi);
      clk=1; #1;
    end
    $finish;
  end
endmodule
"""


def store(extra):
    def observe(path, before):
        inst = f"dut.{path}"
        return (f'$display("OBS audit_top.{path} %0d 0 %0d %0d %0d",'
                f'{inst}.en,{inst}.d,{before},{inst}.q);')

    spare = "optional_lane.spare"
    return f"""module probe;
  logic ca=0, cb=0, valid, data, result, old_a, old_b, old_s;
  audit_top dut(.*);
  initial begin
    valid=1; data=0; #1; ca=1; #1; ca=0; cb=1; #1; cb=0; #1;
    for (int i=0; i<4; i++) begin
      {{valid,data}}=i[1:0]; #1;
      old_a=dut.a.cell_i.q;
      {"old_s=dut.optional_lane.spare.q;" if extra else ""}
      ca=1; #1;
      {observe("a.cell_i","old_a")}
      {observe(spare,"old_s") if extra else ""}
      ca=0; valid=1; data=~i[0]; #1; ca=1; #1; ca=0; #1;
      valid=i[1]; old_b=result; #1; cb=1; #1;
      {observe("b.cell_i","old_b")}
      cb=0; #1;
    end
    $finish;
  end
endmodule
"""


def simulate(key, raw):
    version = subprocess.check_output(["verilator", "--version"], text=True, timeout=10)
    if not version.startswith("Verilator 5.040 "):
        raise ValueError("Verilator 5.040 required")
    with TemporaryDirectory() as work:
        Path(work, "design.sv").write_bytes(raw)
        Path(work, "probe.sv").write_text(LANES if key == "lanes" else store(key == "on"))
        subprocess.run(["verilator", "--binary", "-j", "2", "--timing", "--top-module",
                        "probe", "design.sv", "probe.sv"], cwd=work, check=True,
                       stdout=subprocess.DEVNULL, timeout=100)
        output = subprocess.check_output(["obj_dir/Vprobe"], cwd=work, text=True, timeout=20)
    return [line for line in output.splitlines() if line.startswith("OBS ")]
