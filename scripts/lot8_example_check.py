"""Simulate the public lot 8 counterexample on all binary states and inputs."""
from pathlib import Path
import subprocess
import tempfile

from rtlprep.dependencies import build_dependency_graph
from rtlprep.manifest import load_design
from rtlprep.native_ledger import require
from rtlprep.runner import analyze, read_ast
from rtlprep.operator_lookup import encode
from scripts.lot8_example import ARMS, TASK, messages, sources

TESTBENCH = """module tb;
  logic clk, rst;
  logic [7:0] d;
  logic [5:0] y;
  system_top dut(.*);
  task automatic tick(input logic reset, input logic [7:0] word);
    rst = reset;
    d = word;
    #1 clk = 1;
    #1 $display("Y=%0d", y);
    clk = 0;
    #1;
  endtask
  initial begin
    clk = 0;
    tick(1, 0);
    // directed
    for (integer state = 0; state < 64; state++)
      for (integer word = 0; word < 256; word++)
        for (integer reset = 0; reset < 2; reset++) begin
          tick(0, {state[5:0], 2'b01});
          tick(reset[0], word[7:0]);
        end
    $finish;
  end
endmodule
"""


def step(previous: int, word: int, *, reset: bool, reverse: bool) -> int:
    data, command = divmod(word, 4)
    if reset:
        return 0
    return data if command == (3 if reverse else 1) else previous


def expected(reverse: bool) -> list[int]:
    reference = [0]
    for word in TASK["words"]:
        reference.append(step(reference[-1], word, reset=False, reverse=reverse))
    for value in range(64):
        for word in range(256):
            for rst in (False, True):
                reference.extend([value, step(value, word, reset=rst, reverse=reverse)])
    return reference


def simulate(folder: Path, reverse: bool) -> list[int]:
    design = sources(reverse)
    for name, text in design.items():
        (folder/name).write_text(text)
    direct = "\n".join(f"    tick(0, 8'd{word});" for word in TASK["words"])
    bench = TESTBENCH.replace("// directed", direct)
    if reverse:
        bench = bench.replace("2'b01", "2'b11")
    (folder/"tb.sv").write_text(bench)
    units = [*sorted(design), "tb.sv"]
    runs = [
        (["iverilog", "-g2012", "-s", "tb", "-o", "sim", *units], ["vvp", "sim"]),
        (["verilator", "--binary", "--timing", "--top-module", "tb", "-j", "2", *units],
         ["./obj_dir/Vtb"]),
    ]
    reference = expected(reverse)
    for build, command in runs:
        subprocess.run(build, cwd=folder, check=True, timeout=100, stdout=subprocess.DEVNULL)
        lines = subprocess.check_output(command, cwd=folder, timeout=30, text=True).splitlines()
        observed = [int(s[2:]) for s in lines if s.startswith("Y=")]
        require(observed == reference, "simulation discrepancy or missing observation")
    return observed


def grant_expression(folder: Path, reverse: bool) -> dict:
    """Check the existing expression report, deliberately outside the three deliveries."""
    design = sources(reverse)
    for name, text in design.items():
        (folder/name).write_text(text)
    manifest = folder/"design.json"
    manifest.write_bytes(encode(dict(top="system_top", sources=sorted(design), include_dirs=[], defines=[])))
    result = analyze(load_design(manifest), folder/"work", timeout=30)
    require(result["status"] == "passed", "elaboration")
    ast = read_ast(folder/"work/elaborated_ast.json")
    graph = build_dependency_graph(ast, expected_top="system_top")
    grant, = [r for r in graph["expressions"]["items"] if r["target"] == "system_top.u_gate.grant"]
    require(grant["coverage"] == "syntax_supported" and grant["source"]["line"] == 2
            and Path(grant["source"]["file"]).resolve() == (folder/"bridge.sv").resolve(), "grant origin")
    return grant["expression"]


def check() -> dict:
    with tempfile.TemporaryDirectory() as d:
        before = messages(Path(d))
        after = messages(Path(d), reverse_stall=True)
    require(before["edges"]["graph"] == after["edges"]["graph"]
            and before["index"]["index"] == after["index"]["index"], "projection changed")
    require(all(before[a] != after[a] for a in ARMS), "lost original text")
    traces, expressions = [], []
    for reverse in (False, True):
        with tempfile.TemporaryDirectory() as d:
            expressions.append(grant_expression(Path(d), reverse))
        with tempfile.TemporaryDirectory() as d:
            traces.append(simulate(Path(d), reverse))
    normal, flipped = expressions
    require(normal["operator"] == flipped["operator"] == "LogicalAnd"
            and normal["left"] == flipped["left"]
            and normal["right"]["operator"] == "LogicalNot"
            and normal["right"]["operand"] == flipped["right"]
            and flipped["right"]["path"] == "system_top.u_gate.stall", "operator lost")
    start = len(TASK["words"]) + 1
    # Compare identical pre-states after their respective setup cycles.
    base, mutant = (trace[start+1::2] for trace in traces)
    require(len(base) == len(mutant) == 32768 and base[1::2] == mutant[1::2] == [0]*16384, "reset")
    differences = sum(a != b for a, b in zip(base, mutant, strict=True))
    require(differences == 2*64*63, "polarity counterexample")
    return dict(binary_transitions_per_version=len(base), disagreements=differences,
                same_index=True, same_graph=True, expressions=expressions,
                directed=[seq[1:start] for seq in traces])


if __name__ == "__main__":
    print(encode(check()).decode())
