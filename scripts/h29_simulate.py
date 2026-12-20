"""Simulate only authenticated public sources recovered from the complete I messages."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.h20_keys import key
from scripts.h20_trials import source
from scripts.h28_chains import simulate
from scripts.h28_contexts import read
from scripts.h28a_ledger import MANIFEST, sha
from scripts.h29_plan import validate
from scripts.h29_reader import recover
from scripts.lot4_check import execute


BENCH = """module tb;
  logic [1:0] sel;
  logic [3:0] d;
  logic a, b;
  wire y, monitor;
  trial dut(.*);
  initial begin
    for (int i=0; i<256; i++) begin
      {sel,d,a,b}=i[7:0]; #1;
      $display("row %0d %b %b",i,y,monitor);
    end
    $finish;
  end
endmodule
"""


def check(name: str, text: str) -> str:
    rows = [line.split() for line in text.splitlines() if line.startswith("row ")]
    require(len(rows) == 256, "incomplete simulation")
    for value, row in enumerate(rows):
        expect, _ = key(name[:-1], int(name[-1]), value)
        # d occupies bits [5:2]. Reduction XOR equals the parity of that nibble.
        monitor = int(value % 4 == 3 or ((value >> 2) % 16).bit_count() % 2 == 1)
        require(row == ["row", str(value), str(expect), str(monitor)], "y or monitor mismatch")
    return sha(encode(rows))


def small(name: str, blob: bytes) -> str:
    require(blob == source(name[:-1], int(name[-1])).encode(), "not the public fixture")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder/"trial.sv").write_bytes(blob)
        (folder/"tb.sv").write_text(BENCH)
        execute(folder, "build", ["iverilog", "-g2012", "-s", "tb", "-o", "sim", "trial.sv", "tb.sv"], "")
        execute(folder, "run", ["vvp", "sim"], "row 255 ")
        return check(name, (folder/"run.log").read_text())


def run(h28: Path, folder: Path) -> dict:
    prior = json.loads(read(h28/"manifest.json", MANIFEST))["chains"]
    plan = validate((folder/"manifest.json").read_bytes())
    pilots, chains, bodies = {}, {}, {}
    for case, row in plan["cases"].items():
        pin = row["arms"]["I"]["sha256"]
        msg = read(folder/"messages"/(pin+".txt"), pin)
        prefix, sep, body = msg.partition(b"\n\n")
        require(sep and sha(prefix+sep) == row["instruction"], "changed prompt")
        g = row["package"]
        require(bodies.setdefault(g, body) == body, "different contexts")
        records = recover(body, indexed=True)
        sources = {tag: raw for tag, _, raw, _ in records}
        require([(v["tag"], v["sha256"]) for v in plan["files"][g]]
                == [(tag, sha(raw)) for tag, raw in sources.items()], "restored source identity")
        panel = row["panel"]
        if panel == "pilot":
            pilots[case] = small(case, sources[""])
        elif panel in prior and panel not in chains:
            actual = simulate(panel, sources)
            require(actual == prior[panel]["observations"], "chain diagnostics or observations")
            chains[panel] = actual
    require(len(pilots) == 8 and chains.keys() == prior.keys() and len(bodies) == 13, "simulation panel")
    return dict(pilots=pilots, chains=chains)


if __name__ == "__main__":
    data = run(Path(sys.argv[1]), Path(sys.argv[2]))
    with Path(sys.argv[3]).open("xb") as target:
        target.write(encode(data))
    print(sha(encode(data)), flush=True)
