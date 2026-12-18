"""Emit a local harness from the authenticated CVA6 snapshot."""
from pathlib import Path
import sys
from scripts.h11_search import snapshot

files, _ = snapshot(*map(Path, sys.argv[1:]))

def lines(file,start,end):
 return '\n'.join(files['core/'+file+'.sv'][start-1:end])
print("""module check;
 typedef struct packed {logic valid;} ex_t;
 typedef struct packed {logic valid; ex_t ex; logic [63:0] result;} entry_t;
 typedef struct packed {logic valid,ex_valid; logic [2:0] trans_id; logic [63:0] data;} wb_t;
 typedef struct packed {entry_t [7:0] sbe; wb_t [4:0] wb;} fwd_t;
 typedef struct packed {int NR_SB_ENTRIES; int NrWbPorts;} cfg_t;
 localparam cfg_t CVA6Cfg = '{8,5};
 fwd_t fwd_i;
 logic [7:0][63:0] fwd_res;
 logic [7:0] fwd_res_valid;
 logic [1:0][2:0] commit_pointer_q,commit_pointer_n;
 logic [1:0] num_commit,commit_ack_i;
 logic flush_i;""")
print(lines('scoreboard',270,270),lines('scoreboard',275,275))
print(lines('issue_read_operands',536,547))
print("""
 initial begin
  fwd_i='0; flush_i=0; commit_pointer_q='0; commit_pointer_q[0]=6;
  commit_ack_i=1; fwd_i.sbe[3].result=7; fwd_i.sbe[3].valid=1;
  #1; if(fwd_res[3]!==7 || commit_pointer_n[0]!==7) $fatal;
  commit_pointer_q[0]=commit_pointer_n[0]; commit_ack_i=3;
  fwd_i.wb[0].valid=1; fwd_i.wb[0].trans_id=3; fwd_i.wb[0].data=19;
  #1; if(fwd_res[3]!==19 || !fwd_res_valid[3] || commit_pointer_n[0]!==1) $fatal;
  commit_pointer_q[0]=commit_pointer_n[0]; commit_ack_i=0; flush_i=1;
  fwd_i.sbe[3].result=9; fwd_i.sbe[3].valid=0; fwd_i.wb[0].ex_valid=1; fwd_i.wb[0].data=25;
  #1; if(fwd_res[3]!==9 || fwd_res_valid[3] || commit_pointer_n[0]!==0) $fatal;
  $display("PASS"); $finish;
 end
endmodule""")
