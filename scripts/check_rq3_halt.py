"""Cross-check local, binary 7S cases using selected source statements in a harness."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

from scripts.rq3_halt import anchors, load, packet, question, select, sources
from scripts.score_rq3_halt import grade, KEY


def harness(files):
    def extract(key, *nums):
        return "\n".join(files[key][i-1] for i in nums)

    # The testbench supplies local ports, tie-offs and packed-field stand-ins.
    return f"""module bench;
logic clk_i=0, rst_ni=1, csr_op_i=0, wfi_q, wfi_d, halt_csr_o;
logic [1:0] irq_i=0;
localparam bit WFI=1, debug_mode_q=0, debug_req_i=0, mip_q=0, mie_q=0;
localparam bit halt_acc_i=0, flush_csr_i=1, flush_acc_i=0, flush_commit_i=0, set_debug_pc_i=0;
localparam logic [63:0] pc_commit_i=256, epc_i=512, trap_vector_base_i=768;
logic fence_active_q=0, fence_i_active_q=0, eret_i=0, ex_valid_i=0;
logic halt_o, halt_frontend_o, set_pc_commit_o;
wire halt_csr_i=halt_csr_o, halt_i=halt_o, set_pc_commit_i=set_pc_commit_o;
logic [63:0] npc_q, npc_d;
{extract("S", 2678,2680,2683,2684,2687,2688,2689,2690,2826)}
{extract("S", 2846,2847,2935,2946,3033)}
end end
{extract("C", 255,257,259,260)}
{extract("C", 95,98,218,219,224,225,230,236,239,249,250)}
always_comb begin
npc_d = 0;
{extract("F", 389,390,391,393,394,395,405,406,407,410,411)}
end
{extract("F", 419,420,422,433,435)}
end end
task automatic tick(input bit op, irq, ret, exc, fence);
  csr_op_i=op; irq_i[1]=irq; eret_i=ret; ex_valid_i=exc;
  fence_active_q=fence; fence_i_active_q=fence;
  #1;
  $write("%0d %0d %0d %0d ",halt_i,halt_frontend_o,set_pc_commit_o,npc_d);
  clk_i=1; #1;
  $display("%0d %0d",wfi_q,npc_q);
  clk_i=0; #1;
endtask
task automatic init_state(input bit q);
  rst_ni=0; #1; rst_ni=1; #1;
  if (q) begin csr_op_i=1; irq_i=0; #1; clk_i=1; #1; clk_i=0; #1; end
endtask
initial begin
  init_state(0); tick(0,0,0,0,1);
  init_state(1); tick(0,0,0,0,0);
  init_state(1); tick(0,0,1,0,0);
  init_state(1); tick(0,0,1,1,0);
  init_state(0); tick(1,0,0,0,0); tick(0,1,0,0,0);
  init_state(0); tick(1,1,0,0,0); tick(0,0,0,0,0);
  init_state(0); tick(0,1,0,0,0);
  init_state(1); tick(0,1,0,0,0);
  init_state(0); tick(0,1,1,0,0);
  init_state(1); tick(0,1,1,0,0);
  $finish;
end
endmodule
""".replace("CVA6Cfg.DebugEn", "1'b1").replace("CVA6Cfg.DcacheFlushOnFenceI", "1'b0").replace(
        "CVA6Cfg.DcacheFlushOnFence", "1'b0").replace("CVA6Cfg.VLEN", "64").replace(
        "CVA6Cfg.RVA", "1'b1").replace("CVA6Cfg.DmBaseAddress[64-1:0]", "64'd0").replace(
        "CVA6Cfg.HaltAddress[64-1:0]", "64'd0").replace("dcsr_q.step", "1'b0").replace("ex_i.valid", "1'b0")


def check(rows):
    assert len(rows) == 12 and all(len(r) == 6 for r in rows)
    for i, v in enumerate("ab"):
        assert rows[i][:2] == KEY["2"+v][0]
        assert [rows[i][0], rows[i][3]] == KEY["3"+v][0]
        assert rows[2+i][2:4] == KEY["4"+v][0]
        trace = rows[4+2*i:6+2*i]
        assert sum([r[4:] for r in trace], []) == KEY["5"+v][0]
        assert [r[0] for r in trace] == KEY["5"+v][1]
        possibilities = rows[8+2*i:10+2*i]
        merged = [a if a == b else None for a, b in zip(*possibilities)]
        assert merged[4:] == KEY["6"+v][0] and [merged[0]] == KEY["6"+v][1]


def verify(root, delivery, report):
    files = sources(root, delivery)
    links = anchors(report, delivery)
    for n, token in {712: "i_frontend (", 719: ".halt_i(halt_ctrl)", 1158: "commit_stage_i (",
                     1161: ".halt_i(halt_ctrl)", 1222: "csr_regfile_i (",
                     1227: ".halt_csr_o(halt_csr_ctrl)", 1389: "controller_i (",
                     1407: ".halt_csr_i(halt_csr_ctrl)", 1410: ".halt_o(halt_ctrl)"}.items():
        assert token.replace(" ", "") in "".join(files["T"][n-1].split())
    for key, (answer, mechanism, lines) in KEY.items():
        level = int(key[0])
        for arm in "FVR":
            prompt = packet(files, select(level, links), question(level, key[1]=="b"), arm)
            raw = json.dumps(dict(answer=answer, mechanism=mechanism, citations=lines.split()))
            assert grade(key, prompt, raw)["joint"]
    with tempfile.TemporaryDirectory() as work:
        (Path(work)/"bench.sv").write_text(harness(files))
        subprocess.run(["verilator", "--binary", "--timing", "-j", "2", "bench.sv"],
                       check=True, cwd=work, timeout=100, stdout=subprocess.DEVNULL)
        text = subprocess.check_output(["obj_dir/Vbench"], cwd=work, text=True, timeout=10)
        rows = [list(map(int, s.split())) for s in text.splitlines() if s.startswith(("0 ", "1 "))]
        check(rows)
        print(json.dumps(rows))


if __name__ == "__main__":
    verify(Path(sys.argv[1]), load(Path(sys.argv[2])), load(Path(sys.argv[3])))
