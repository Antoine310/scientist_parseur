"""Source expectations and a byte-addressed scoreboard independent of rule lowering."""
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path

from rtlprep.native_ledger import require
from rtlprep.raw_anchors import source_bytes
from scripts.lot4_check import execute


FILE = "vendor/pulp-platform/tech_cells_generic/src/rtl/tc_sram.sv"
PARAMETERS = dict(NumWords=256, DataWidth=64, ByteWidth=8, NumPorts=1, Latency=1,
                  SimInit=int.from_bytes(b"none"), PrintSimCfg=0, ImplKey=int.from_bytes(b"none"),
                  AddrWidth=8, BeWidth=8)
SITES = {85: (115, "always_comb"), 89: (117, "rdata_o[i] ="), 98: (119, "rdata_d[i][j] ="),
         105: (121, "rdata_d[i][Latency-1] ="), 131: (130, "always_ff @(posedge clk_i or negedge rst_ni)"),
         140: (133, "r_addr_q[i] <="), 154: (140, "rdata_q[i][j] <= rdata_d[i][j]"),
         172: (151, "sram[addr_i[i]][j*ByteWidth+:ByteWidth] <="), 180: (156, "r_addr_q[i] <= addr_i[i]")}


def cohort(root, ref):
    source = source_bytes(root, FILE, ref["configuration"]["files"][FILE])
    lines = source.decode().splitlines()
    require(ref["files"][231] == FILE, "foreign SRAM file")
    owners = {}
    for owner, row in ref["instances"].items():
        if row["module"] != "tc_sram":
            continue
        for slot, (line, start) in SITES.items():
            text = lines[line-1]
            kind = "process" if start.startswith("always") else "assignment"
            require(text.strip().startswith(start) and row["sites"][slot] ==
                    [kind, "body", [231, line, text.index(start)+1]], "foreign SRAM position")
        owners[owner, 85] = 131
    require(len(owners) == 36, "SRAM cohort")
    return owners, source


def vectors():
    # rst_ni, req, we, address, data, byte enable. Never compare uninitialised data.
    yield 1, 0, 0, 0, 0, 0
    yield 0, 1, 1, 0, 1, 255
    for addr in range(256):
        yield 1, 1, 1, addr, (addr + 1) * 0x01000000000001, 255
    for addr in range(256):
        yield 1, 1, 0, addr, 0, 0
        # Every enabled byte flips on a collision.
        yield 1, 1, 1, addr, ((addr + 1) * 0x01000000000001) ^ (2**64-1), addr
        yield 1, 0, 1, addr ^ 255, 0, 255
    yield 1, 1, 1, 42, 0xAAAAAAAAAAAAAAAA, 255
    yield 0, 1, 1, 255, 0, 255
    yield 1, 0, 0, 42, 0, 0
    yield 1, 1, 0, 255, 0, 0
    yield 1, 1, 0, 42, 0, 0


@dataclass
class Memory:
    words: dict = field(default_factory=dict)
    held: int | None = None
    data: int | None = None

    def snapshot(self, addr):
        return self.held, self.data, self.words.get(addr)

    def step(self, vector):
        rst, req, we, addr, value, mask = vector
        if not rst:
            self.held = 0
        before = self.snapshot(addr)
        if rst:
            if req and not we:
                self.held = addr
            self.data = self.words.get(self.held)
            if req and we:
                old = self.words.get(addr)
                require(old is not None or mask == 255, "unknown untouched bytes")
                word = bytearray((old or 0).to_bytes(8, "little"))
                for i, byte in enumerate(value.to_bytes(8, "little")):
                    if mask & (1 << i):
                        word[i] = byte
                self.words[addr] = int.from_bytes(word, "little")
        return before, self.snapshot(addr)


WARNINGS = [
    "%Warning-WIDTHTRUNC: tc_sram.sv:96:31: Operator ASSIGN expects 64 bits on the Assign RHS, "
    "but Assign RHS's REPLICATE generates 2048 bits.",
    "%Warning-WIDTHEXPAND: tc_sram.sv:93:7: Operator CASE expects 48 bits on the Case expression, "
    "but Case expression's VARREF 'SimInit' generates 32 bits.",
    "%Warning-UNSIGNED: tc_sram.sv:118:36: Comparison is constant due to unsigned arithmetic",
]


def check_diagnostics(log):
    observed = [s for s in log.splitlines() if s.startswith(("%Warning", "%Error"))]
    require(sorted(observed) == sorted(WARNINGS), "unexpected SRAM diagnostics")
    return observed


BENCH = """module bench;
  logic clk_i, rst_ni, req_i, we_i;
  logic [7:0] addr_i, be_i;
  logic [63:0] wdata_i, rdata_o;
  logic [82:0] inputs [0:N-1];
  tc_sram #(.NumWords(256), .DataWidth(64), .ByteWidth(8), .NumPorts(1),
            .Latency(1), .SimInit("none"), .PrintSimCfg(0)) dut (.*);
  task automatic observe(input int n, input bit post);
    $display("ROW %0d %b %h %h %h", n, post, dut.r_addr_q[0], rdata_o, dut.sram[addr_i]);
  endtask
  initial begin
    $readmemh("stim.hex",inputs);
    clk_i=0;
    for (int n=0; n<N; n++) begin
      {rst_ni,req_i,we_i,addr_i,wdata_i,be_i}=inputs[n];
      #1; observe(n,0); clk_i=1;
      #1; observe(n,1); clk_i=0;
      #1;
    end
    $display("DONE");
    $finish;
  end
endmodule
"""


def compare(rows):
    machine, checked, excluded = Memory(), [0]*3, [0]*3
    faults = dict(write_first=0, live_address=0, stale_data=0, reset_clears=0)
    cases = list(vectors())
    require(len(rows) == 2*len(cases), "missing sample")
    for n, vector in enumerate(cases):
        rst, req, we, addr, _, _ = vector
        pre, post = machine.step(vector)
        for phase, expected in enumerate((pre, post)):
            tag, i, p, *actual = rows[2*n + phase].split()
            require((tag, i, p) == ("ROW", str(n), str(phase)) and len(actual) == 3, "sample order")
            for k, wanted in enumerate(expected):
                if wanted is None:
                    excluded[k] += 1
                else:
                    require(int(actual[k], 16) == wanted, f"sample {n} phase {phase} signal {k}")
                    checked[k] += 1
        if rst and post[1] is not None:
            faults["write_first"] += int(req and we and addr == pre[0] and post[1] != post[2])
            faults["live_address"] += int(not req and pre[2] is not None and pre[2] != post[1])
            faults["stale_data"] += int(pre[1] is not None and pre[1] != post[1])
        elif not rst and pre[1]:
            faults["reset_clears"] += 1
    require(all(faults.values()), "insensitive trace")
    return dict(cycles=len(cases), checks=checked, unknown_excluded=excluded, discriminating_cycles=faults)


def simulate(folder: Path, source: bytes):
    cases = list(vectors())
    content = "".join(f"{4*r+2*q+w:x}{a:02x}{d:016x}{m:02x}\n" for r, q, w, a, d, m in cases)
    (folder/"tc_sram.sv").write_bytes(source)
    (folder/"bench.sv").write_text(BENCH.replace("N-1", f"{len(cases)-1}").replace("n<N", f"n<{len(cases)}"))
    (folder/"stim.hex").write_text(content)
    execute(folder, "build", ["verilator", "--binary", "-Wno-fatal", "--timing", "--top-module", "bench",
                              "-j", "2", "-MAKEFLAGS", "OBJCACHE= CFG_LDFLAGS_VERILATED=",
                              "tc_sram.sv", "bench.sv"], "")
    warnings = check_diagnostics((folder/"build.log").read_text())
    execute(folder, "simulation", ["obj_dir/Vbench"], "DONE")
    trace = [s for s in (folder/"simulation.log").read_text().splitlines() if s.startswith("ROW ")]
    return dict(compare(trace), warnings=warnings, stimulus_sha256=sha256(content.encode()).hexdigest())


def verify_link(link, source):
    def loop(name, stop=1):
        return dict(variable=name, start=0, stop_exclusive=stop, step=1)

    run = [["!rst_ni", False], loop("i")]
    access = run + [["req_i[i]", True]]
    paths = {133: [["!rst_ni", True], loop("i")],
             140: run + [["Latency != 0", True], loop("j")],
             151: access + [["we_i[i]", True], loop("j", 8), ["be_i[i][j]", True]],
             156: access + [["we_i[i]", False]]}
    lines = source.decode().splitlines()
    updates = []
    for line, path in paths.items():
        text = lines[line-1]
        updates.append(dict(at=[231, line, len(text)-len(text.lstrip())+1], path=path,
                            assignment=text.strip().removesuffix(";")))
    def packed(*widths):
        return [["packed", n-1, 0] for n in widths]

    shapes = dict(clk_i=[], rst_ni=[], req_i=packed(1), we_i=packed(1), addr_i=packed(1, 8),
                  r_addr_q=packed(1, 8), be_i=packed(1, 8), wdata_i=packed(1, 64),
                  rdata_o=packed(1, 64), rdata_q=packed(1, 1, 64), rdata_d=packed(1, 1, 64),
                  sram=[["unpacked", 255, 0], *packed(64)])
    expected = dict(parameters=PARAMETERS, process=131, at=[231, 130, 5], shapes=shapes,
                    edges=[["PosEdge", "clk_i"], ["NegEdge", "rst_ni"]], updates=updates,
                    links=[dict(at=[231, 140, 15], d="rdata_d", q="rdata_q", width=64,
                                producers=[[231, 119, 11], [231, 121, 9]],
                                consumers=[[231, 117, 9], [231, 119, 11]])])
    require(link == expected, "register link, paths or specialization")
