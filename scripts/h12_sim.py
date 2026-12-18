"""Generate a local HDL testbench with verbatim pinned frontend excerpts."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from scripts.h12_oracle import BASE, oracle
from scripts.rq3_halt import FILES, PIN

HEADER = """
module h12;
  localparam config_pkg::cva6_cfg_t CVA6Cfg =
      build_config_pkg::build_config(cva6_config_pkg::cva6_cfg);
  typedef struct packed {
    logic valid;
    logic [CVA6Cfg.VLEN-1:0] pc, target_address;
    logic is_mispredict, is_taken;
    ariane_pkg::cf_t cf_type;
  } resolve_t;
  resolve_t resolved_branch_i;
  logic clk_i, rst_ni, flush_i, halt_i, set_pc_commit_i;
  logic eret_i, ex_valid_i, set_debug_pc_i, fence, sfence, csr, halt;
  logic bp_valid, if_ready, replay, is_mispredict, is_branch;
  logic is_return=0, is_jalr=0, speculative_q, speculative_d, npc_rst_load_q=0;
  logic [63:0] npc_q, npc_d, pc_commit_i=1024, replay_addr=768, predict_address=514;
  logic [63:0] boot_addr_i=0, epc_i=1280, trap_vector_base_i=1536;
  struct packed {logic kill_s1,kill_s2; logic [63:0] vaddr;} icache_dreq_o;
  controller #(.CVA6Cfg(CVA6Cfg), .bp_resolve_t(resolve_t)) ctrl (
    .clk_i, .rst_ni, .v_i(1'b0), .flush_dcache_ack_i(1'b0),
    .halt_csr_i(halt), .halt_acc_i(1'b0), .eret_i, .ex_valid_i,
    .set_debug_pc_i, .resolved_branch_i, .flush_csr_i(csr), .fence_i_i(1'b0),
    .fence_i(fence), .sfence_vma_i(sfence), .hfence_vvma_i(1'b0),
    .hfence_gvma_i(1'b0), .flush_commit_i(1'b0), .flush_acc_i(1'b0),
    .halt_o(halt_i), .flush_if_o(flush_i), .set_pc_commit_o(set_pc_commit_i)
  );
"""
CHECK = """
  task automatic check_step(input logic [12:0] inputs, input logic [3:0] controls,
                            input logic [63:0] addr, pc, input logic spec);
    {bp_valid,if_ready,replay,is_branch,resolved_branch_i.valid,
     resolved_branch_i.is_mispredict,csr,fence,halt,eret_i,sfence,
     ex_valid_i,set_debug_pc_i} = inputs;
    #1;
    if ({flush_i,set_pc_commit_i,icache_dreq_o.kill_s1,icache_dreq_o.kill_s2}
        !== controls || icache_dreq_o.vaddr !== addr) $fatal(1,"before");
    clk_i=1; #1;
    if (npc_q !== pc || speculative_q !== spec) $fatal(1,"after");
    clk_i=0; #1;
  endtask
  initial begin
    if(CVA6Cfg.FETCH_ALIGN_BITS!=2 || CVA6Cfg.VLEN!=64) $fatal(1,"config");
    resolved_branch_i='0; resolved_branch_i.target_address=896;
"""


def bench(root):
    for k in ("F", "T", "C"):
        require(sha256((root/FILES[k]).read_bytes()).hexdigest() == PIN[k], "RTL drift")
    lines = (root/FILES["F"]).read_text().splitlines()
    out = [HEADER, *(lines[i-1] for i in [306, 316, 319, 327]), *lines[352:413], CHECK]
    out[0] += """
  always @(posedge clk_i) if (rst_ni) begin
""" + "\n".join(lines[434:436]) + "\n  end\n"
    for _, seq in json.loads((BASE/"scenarios.json").read_bytes()):
        out.append("clk_i=0; rst_ni=0; #1; clk_i=1; #1; clk_i=0; rst_ni=1; npc_q=258; speculative_q=0; #1;")
        for flags, row in zip(seq, oracle(seq)[0], strict=True):
            bits = "".join(str(int(bool(set(flags) & set(x))))
                           for x in ("P", "N", "R", "B", "MT", "MU", "C", "F", "H", "E", "S", "X", "D"))
            controls = "".join(map(str, row[:4]))
            out.append(f"check_step(13'b{bits},4'b{controls},{row[4]},{row[5]},{row[6]});")
    out.extend(['$display("H12 passed"); $finish; end', "endmodule"])
    return "\n".join(out)


if __name__ == "__main__":
    print(bench(Path(sys.argv[1])))
