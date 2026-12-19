"""Fixed local reference equations, independent of the path extractor."""
from pathlib import Path

from rtlprep.native_ledger import require
from rtlprep.raw_anchors import source_bytes

# Inclusive line ranges in the pinned processes, independently of native slots.
PROCESSES = {
    "ex_stage": [(452, 469)],
    "controller": [(1433, 1463)],
    "int_controller": [(59, 67)],
    "aligner": [(66, 89)],
    "load_store_unit": [(184, 200), (299, 313)],
}
INPUTS = {
    "ex_valid_o": 1, "wb_ready_i": 1, "regfile_we_i": 1, "lsu_err_i": 1, "regfile_waddr_i": 6,
    "jump_done": 1, "id_ready_i": 1, "data_err_i": 1, "irq_i": 32, "irq_sec_i": 1,
    "update_state": 1, "fetch_rdata_i": 32, "hwlp_update_pc_i": 1, "hwlp_addr_i": 32,
    "ctrl_update": 1, "data_type_ex_i": 2, "data_sign_ext_ex_i": 2, "data_we_ex_i": 1,
    "data_load_event_ex_i": 1, "resp_valid": 1, "data_misaligned_ex_i": 1,
    "data_misaligned_o": 1, "resp_rdata": 32, "data_rdata_ext": 32,
}
# Width and next value for rst_n=1. A free-standing flop retains its old
# output when not scheduled. No such inference outside this harness.
REFERENCE = {
    "regfile_we_lsu": (1, "ex_valid_o ? (regfile_we_i && !lsu_err_i) : (!wb_ready_i && regfile_we_lsu)"),
    "regfile_waddr_lsu": (6, "ex_valid_o && regfile_we_i && !lsu_err_i ? regfile_waddr_i : regfile_waddr_lsu"),
    "jump_done_q": (1, "jump_done && !id_ready_i"),
    "data_err_q": (1, "data_err_i"),
    "irq_q": (32, "irq_i & 32'hffff0888"),
    "irq_sec_q": (1, "irq_sec_i"),
    "r_instr_h": (16, "update_state ? fetch_rdata_i[31:16] : r_instr_h"),
    "hwlp_addr_q": (32, "!update_state && hwlp_update_pc_i ? hwlp_addr_i : hwlp_addr_q"),
    "data_type_q": (2, "ctrl_update ? data_type_ex_i : data_type_q"),
    "data_sign_ext_q": (2, "ctrl_update ? data_sign_ext_ex_i : data_sign_ext_q"),
    "data_we_q": (1, "ctrl_update ? data_we_ex_i : data_we_q"),
    "data_load_event_q": (1, "ctrl_update ? data_load_event_ex_i : data_load_event_q"),
    "rdata_q": (32, "!resp_valid || data_we_q ? rdata_q : "
                "(data_misaligned_ex_i || data_misaligned_o ? resp_rdata : data_rdata_ext)"),
}


def excerpt(root: Path, checksums: dict, file: str, a: int, b: int) -> str:
    lines = source_bytes(root, file, checksums[file]).decode().splitlines()
    require(1 <= a <= b <= len(lines), "excerpt")
    return "\n".join(lines[a-1:b])


def forwarding(block: str, reverse=False) -> str:
    # Packed subset of the fields used by the unmodified always_comb block.
    ports = range(5) if reverse else range(4, -1, -1)
    wins = [f"(fwd_i.wb[{j}].valid && !fwd_i.wb[{j}].ex_valid && fwd_i.wb[{j}].trans_id==k)"
            for j in ports]
    data = "".join(f"{ok} ? fwd_i.wb[{j}].data : " for ok, j in zip(wins, ports))
    valid = " || ".join(wins)
    return """
module local_fwd(input logic [872:0] bits, output logic ok);
 typedef struct packed {logic valid;} ex_t;
 typedef struct packed {logic valid; ex_t ex; logic [63:0] result;} entry_t;
 typedef struct packed {logic valid,ex_valid; logic [2:0] trans_id; logic [63:0] data;} wb_t;
 typedef struct packed {entry_t [7:0] sbe; wb_t [4:0] wb;} fwd_t;
 typedef struct packed {int NR_SB_ENTRIES; int NrWbPorts;} cfg_t;
 localparam cfg_t CVA6Cfg = '{8,5};
 fwd_t fwd_i;
 assign fwd_i=bits;
 logic [7:0][63:0] fwd_res;
 logic [7:0] fwd_res_valid;
""" + block + """
 logic [7:0] correct;
 for (genvar k=0;k<8;k++) begin
   wire [63:0] expected = """ + data + """fwd_i.sbe[k].result;
   wire good = """ + valid + """ || (fwd_i.sbe[k].valid && !fwd_i.sbe[k].ex.valid);
   assign correct[k] = (expected==fwd_res[k] && good==fwd_res_valid[k]);
 end
 assign ok=&correct;
endmodule
"""


FWD_SIM = """
module tb;
 logic [872:0] bits;
 wire ok;
 local_fwd dut(.*);
 initial begin
  for (int k=0;k<8;k++)
   for(int m=0;m<1024;m++) begin
    bits='0;
    for(int j=0;j<8;j++)
     bits[345+66*j +: 66]={m[0]^j[0],m[1]^j[1],32'h55555555,j};
    for(int j=0;j<5;j++)
     bits[69*j +: 69]={m[j],m[j+5],k[2:0],32'hfeed0000,j};
    #1;
    if(ok!==1) $fatal(1,"forwarding k=%d mask=%d",k,m);
   end
  $display("PASS forward 8192");
  $finish;
 end
endmodule
"""


def register_harness(blocks: str, models: dict[str, str], mutant=False) -> str:
    """Compare both independent equations and extracted routes on the same prestate."""
    require(models.keys() == REFERENCE.keys(), "targets")
    size = sum(INPUTS.values())
    lines = [f"module registers(input logic clk,rst_n,input logic [{size-1}:0] bits,"
             "output logic ok,cleared);"]
    offset = 0
    for name, width in INPUTS.items():
        lines.append(f"wire [{width-1}:0] {name}=bits[{offset} +: {width}];")
        offset += width
    for name, (width, _) in REFERENCE.items():
        lines.append(f"logic [{width-1}:0] {name},gold_{name},path_{name};")
    # Other LHS in the six blocks are sinks only, outside the relation.
    lines.append("""
localparam logic [31:0] IRQ_MASK=32'hffff0888;
localparam RESET=1'b0, ALIGNED32=1'b0;
logic ctrl_fsm_cs,debug_mode_q,illegal_insn_q,debug_req_entry_q,debug_force_wakeup_q;
wire ctrl_fsm_ns=0,debug_mode_n=0,illegal_insn_n=0,debug_req_entry_n=0,debug_force_wakeup_n=0;
logic state,aligner_ready_q,hwlp_update_pc_q;
wire next_state=0,aligner_ready_o=0;
logic [31:0] pc_q;
wire [31:0] pc_n=0,data_addr_int=0;
logic [1:0] rdata_offset_q;
""")
    lines.extend([blocks, "always @(posedge clk) begin"])
    checks = []
    for name, (_, rhs) in REFERENCE.items():
        expr = models[name]
        if mutant and name == "rdata_q":
            require("data_we_q" in expr, "old state")
            expr = expr.replace("data_we_q", "(ctrl_update ? data_we_ex_i : data_we_q)")
        lines.append(f"gold_{name} <= rst_n ? ({rhs}) : '0;")
        lines.append(f"path_{name} <= {expr};")
        checks.extend([f"({name} == gold_{name})", f"({name} == path_{name})"])
    lines += ["end", "assign ok=" + " && ".join(checks) + ";",
              "assign cleared=({" + ",".join(REFERENCE) + "}=='0);", "endmodule"]
    return "\n".join(lines)


def register_sim() -> str:
    size = sum(INPUTS.values())
    return f"""
module tb;
 logic clk,rst_n;
 logic [{size-1}:0] bits;
 wire ok, cleared;
 registers dut(.*);
 task tick;
   begin
    #1; clk=1; #1;
    if(ok!==1) $fatal(1,"edge mismatch");
    clk=0; #1;
   end
 endtask
 initial begin
  clk=0; rst_n=1; bits='0;
  #1; rst_n=0; #1;
  if(cleared!==1) $fatal(1,"async initial");
  tick();
  rst_n=1;
  // A read response and a store update coincide. Read the old load flag.
  bits[{sum(list(INPUTS.values())[:list(INPUTS).index("ctrl_update")])}]=1;
  bits[{sum(list(INPUTS.values())[:list(INPUTS).index("data_we_ex_i")])}]=1;
  bits[{sum(list(INPUTS.values())[:list(INPUTS).index("resp_valid")])}]=1;
  bits[{size-1} -: 32]=32'hcafe1234;
  tick();
  if(dut.rdata_q!==32'hcafe1234 || dut.data_we_q!==1) $fatal(1,"prestate");
  bits[{size-1} -: 32]=32'h12345678;
  bits[{sum(list(INPUTS.values())[:list(INPUTS).index("data_we_ex_i")])}]=0;
  tick();
  if(dut.rdata_q!==32'hcafe1234 || dut.data_we_q!==0) $fatal(1,"prestate converse");
  for(integer n=0;n<4096;n=n+1) begin
   for(integer k=0;k<{size};k=k+1)
    bits[k] = ((n*17+k*13) >> (k%12)) & 1;
   tick();
  end
  bits='1; tick();
  if(cleared!==0) $fatal(1,"reset precondition");
  rst_n=0; #1;
  if(cleared!==1) $fatal(1,"async between clocks");
  $display("PASS registers 4100");
  $finish;
 end
endmodule
"""
