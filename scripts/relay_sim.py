"""Exhaustive binary relay transition observations with real setup edges."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from rtlprep.native_ledger import require
from scripts.q7_cases import PINS
from scripts.q7_transfer import ROOT
from scripts.relay_step import model, unpack

BENCH = """module probe;
 logic clk, wipe, load, neg, fire;
 logic [3:0] data;
 wire [3:0] result;
 relay r(.*);
 task automatic tick;
    #1; clk=1; #1; clk=0; #1;
 endtask
 initial begin
    clk=0;
    for (int i=0; i<65536; i++) begin
      wipe=0; load=1; neg=0; fire=0; data=~i[11:8]; tick;
      neg=1; fire=1; data=i[15:12]; tick;
      if (r.u !== i[15:12] || result !== i[11:8]) $fatal(1,"setup");
      {data,wipe,load,neg,fire}=i[7:0]; tick;
      $display("OBS %0d %0d %0d %0d", i,r.u,r.v,result);
    end
    $finish;
 end
endmodule
"""


def check(lines, step):
    trace = bytearray()
    for line in lines:
        if not line.startswith("OBS "):
            continue
        i, u, v, result = map(int, line.split()[1:])
        require(i == len(trace)//3 and i < 65536, "observation sequence")
        require(step(*unpack(i)) == (u, v, result), f"RTL mismatch {i}")
        trace.extend((u, v, result))
    require(len(trace) == 3*65536, "incomplete trace")
    return bytes(trace)


def simulate(root):
    source = ROOT/"relay.sv"
    require(sha256(source.read_bytes()).hexdigest() == PINS["relay"], "changed RTL")
    version = subprocess.check_output(["verilator", "--version"], text=True)
    require(version.startswith("Verilator 5.040 "), "version")
    with tempfile.TemporaryDirectory() as work:
        Path(work, "probe.sv").write_text(BENCH)
        subprocess.run(["verilator", "--binary", "--timing", "--top-module", "probe",
                        source, "probe.sv"], cwd=work, check=True, stdout=subprocess.DEVNULL,
                       timeout=95)
        raw = subprocess.check_output(["obj_dir/Vprobe"], cwd=work, text=True, timeout=15)
    trace = check(raw.splitlines(), model(root))
    result = json.loads((root/"relay-step.json").read_bytes())
    require(result["sha256"] == sha256(trace).hexdigest(), "table disagreement")
    return dict(tool="Verilator 5.040", source=PINS["relay"], trace=trace.hex(), **result)


if __name__ == "__main__":
    print(json.dumps(simulate(Path(sys.argv[1])/"rq-o8-views"), sort_keys=True))
