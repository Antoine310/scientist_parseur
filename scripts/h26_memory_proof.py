"""Binary one-transition miter on two verbatim process bodies. State is initially free."""
from hashlib import sha256
from pathlib import Path

from rtlprep.local_priority import lane, equation
from rtlprep.native_ledger import require
from scripts.lot4_check import execute


def projection(rule):
    require(set(rule["targets"]) == {"rdata_o", "rdata_d"} and set(rule["writes"]) == {"89", "98", "105"}
            and rule["targets"]["rdata_d"]["dimensions"] == [1, 1], "register interface")
    idle = dict(at=[231, 118, 9], loop=93, iterations=0,
                domain=dict(start=0, step=1, stop_exclusive=0, variable="j"))
    require(rule["specialized"] == [idle] and rule["writes"]["98"]["inactive"] == idle,
            "inactive assignment")
    require(rule["memory_reads"] == [dict(at=[231, 121, pos], name="sram", width=64, words=256, index=expr)
                                    for pos, expr in [(58, "addr_i[0]"), (76, "r_addr_q[0]")]],
            "memory alternatives")
    values = {}
    for dest, slot in (("rdata_o", 89), ("rdata_d", 105)):
        target = rule["targets"][dest]
        event, = target["events"]
        require(target["cells"] == 1 and target["width"] == 64 and event["slot"] == slot
                and event["index"] == event["iteration"] == 0 and not event["tests"]
                and (dest == "rdata_o" or event["coordinates"] == [0, 0]), "data lane")
        values[dest] = equation(lane(target["events"], 0))
    return values


def miter(source: bytes, values: dict) -> str:
    lines = source.decode().splitlines()
    comb, ff = ["\n".join(lines[a-1:b]) for a, b in [(115, 123), (130, 161)]]
    return """module check(input logic clk_i, rst_ni, input logic [0:0] req_i, we_i,
  input logic [0:0][7:0] addr_i, be_i, input logic [0:0][63:0] wdata_i,
  input logic [7:0] watch, output logic local_ok, step_ok, bad_addr, bad_delay, bad_write, bad_mask);
  localparam int unsigned NumPorts=1, Latency=1, ByteWidth=8, BeWidth=8, AddrWidth=8;
  logic [63:0] sram [255:0];
  logic [0:0][0:0][63:0] rdata_q, rdata_d;
  logic [0:0][63:0] rdata_o;
  logic [0:0][7:0] r_addr_q;
""" + comb + "\n" + ff + f"""
  logic [63:0] exp_data, exp_word, sampled_live, unmasked;
  logic [7:0] exp_addr, observed;
  wire [7:0] pick = (req_i[0] && !we_i[0]) ? addr_i[0] : r_addr_q[0];
  always @(posedge clk_i) begin
    exp_addr <= pick;
    exp_data <= sram[pick];
    sampled_live <= sram[addr_i[0]];
    observed <= watch;
    unmasked <= (req_i[0] && we_i[0] && watch==addr_i[0]) ? wdata_i[0] : sram[watch];
    for(int k=0;k<8;k++)
      exp_word[k*8+:8] <= (req_i[0] && we_i[0] && (watch==addr_i[0]) && be_i[0][k]) ?
        wdata_i[0][k*8+:8] : sram[watch][k*8+:8];
  end
  assign local_ok = rdata_o[0]==rdata_q[0][0] && rdata_o[0]==({values['rdata_o']}) &&
    rdata_d[0][0]==({values['rdata_d']}) && rdata_d[0][0]==sram[pick];
  assign step_ok = rdata_o[0]==exp_data && r_addr_q[0]==exp_addr && sram[observed]==exp_word;
  assign bad_delay = rdata_o[0]==rdata_d[0][0];
  assign bad_addr = rdata_o[0]==sampled_live;
  assign bad_write = rdata_o[0]==sram[exp_addr];
  assign bad_mask = sram[observed]==unmasked;
endmodule
"""


# No initialisation constraint. One common synchronous step with inactive reset.
QUERY = """
(declare-const cur |check_s|)
(declare-const nxt |check_s|)
(assert (|check_h| cur))
(assert (|check_h| nxt))
(assert (|check_n rst_ni| cur))
(assert (|check_n rst_ni| nxt))
(assert (|check_t| cur nxt))
(assert (not (|check_n {output}| {state})))
(check-sat)
"""


def prove(folder: Path, code: str):
    (folder/"check.sv").write_text(code)
    execute(folder, "model", ["yosys", "-m", "slang", "-p",
            "read_slang --top check check.sv; prep -top check -flatten; async2sync; "
            "dffunmap; write_smt2 -wires check.smt2"], "Found and reported 0 problems")
    warnings = [s for s in (folder/"model.log").read_text().splitlines() if "Warning:" in s]
    require(warnings == [r"check.sv:20: Warning: asynchronous load value missing for variable '\rdata_q'"],
            "asynchronous diagnostics")
    model = (folder/"check.smt2").read_text()
    require("; yosys-smt2-memory sram 8 64 " in model, "missing symbolic memory")
    results = {}
    for output in ("local_ok", "step_ok", "bad_delay", "bad_addr", "bad_write", "bad_mask"):
        state = "cur" if output == "local_ok" else "nxt"
        expected = "sat" if output.startswith("bad_") else "unsat"
        name = output+".smt2"
        (folder/name).write_text(model+QUERY.format(output=output, state=state))
        execute(folder, output, ["bitwuzla", name], expected)
        require((folder/(output+".log")).read_text().splitlines() == [expected], "unexpected SMT result")
        results[output] = expected
    return dict(code_sha256=sha256(code.encode()).hexdigest(), warnings=warnings,
                reset="inactive at both steps", violations=results)
