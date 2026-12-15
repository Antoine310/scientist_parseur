"""Validate public pilot questions against a fixed Verilator bench."""
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

from scripts.rtlprep_pilot import generate, transition


def simulate(folder, width, clear_last):
    statements = []
    expected = []
    for ctrl in range(16):
        for d in (0, 2):
            statements.extend(["reset=0; load=1; clear=0; invert=0; d=4; #1; clk=1; #1; clk=0; #1;",
                               f"{{reset,load,clear,invert}}=4'd{ctrl}; d={d}; #1; clk=1; #1;",
                               '$display("ROW %0d", q); clk=0; #1;'])
            expected.append(transition(width, clear_last, 5, d, ctrl))
    statements.extend(["reset=1; #1; clk=1; #1; clk=0; #1;",
                       "reset=0; load=0; clear=0; invert=0; d=2; #1; clk=1; #1;",
                       '$display("ROW %0d", q); clk=0; #1;'])
    expected.append(transition(width, clear_last, 0, 2, 0))
    bench = ["module tb;", "logic clk, reset, load, clear, invert;",
             f"logic [{width-1}:0] d, q;", "pilot dut(.*);", "initial begin", "clk=0;"]
    (folder/"tb.sv").write_text("\n".join(bench+statements+["$finish;", "end", "endmodule", ""]))
    subprocess.run(["verilator", "--binary", "--timing", "--top-module", "tb", "pilot.sv", "tb.sv"],
                   cwd=folder, check=True, timeout=60, stdout=subprocess.DEVNULL)
    run = subprocess.run(["./obj_dir/Vtb"], cwd=folder, check=True, capture_output=True, text=True, timeout=10)
    observed = [int(s.split()[1]) for s in run.stdout.splitlines() if s.startswith("ROW ")]
    assert observed == expected
    return observed


def check(out):
    version = subprocess.check_output(["verilator", "--version"], text=True, timeout=10).split()[1]
    assert version == "5.040"
    out.mkdir(parents=True)
    for width in (4, 8):
        for clear_last in (True, False):
            with TemporaryDirectory() as tmp:
                folder = Path(tmp)/"design"
                public, answers = generate(folder, width, clear_last)
                observed = simulate(folder, width, clear_last)
                assert [observed[i] for i in (10, 13, 1)] == [a["value"] for a in answers[:3]]
                assert answers[3]["value"] is None and observed[1] != observed[-1]
                summary = dict(pilot_only=True, public=public, oracle=answers,
                               observations=observed, verilator=version)
                print(width, clear_last, len(observed), public["source_sha256"])
                (out/f"w{width}-{int(clear_last)}.json").write_text(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    check(Path(sys.argv[1]))
