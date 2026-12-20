"""Private answer computation. Only the separate problem texts go to the API."""
from pathlib import Path
from cases import cases
from harness import bench
import json,re,sys

def emit(exprs):
    return ''.join(f'$write(" %0d", {expr});\n' for expr in exprs.split())
def sample(seq):
    return ''.join(f'{change}\n#1;\n'+emit(fields) for change,fields in seq)
def code(k):
    if k=='D1':
        return sample([('',"""O.rs1 O.rd O.use_imm $signed(O.result) ($signed(r[O.rs1])+(O.use_imm?$signed(O.result):$signed(r[O.rs2])))""")])
    if k=='D2':
        calc='((O.op==NE&&is_control_flow_instr_o&&r[O.rs1]!=r[O.rs2])?(longint\'(pc_i)+$signed(O.result)):(longint\'(pc_i)+4))'
        return sample([('r[14]=12; r[9]=7;', 'O.rs1 O.rs2 $signed(O.result) '+calc),('instruction_i[7]=~instruction_i[7];','$signed(O.result) '+calc)])
    if k=='D3':return sample([('','O.fu $signed(O.result) is_control_flow_instr_o'),('instruction_i[14:12]=3;', 'O.fu O.rs2 O.rd $signed(O.result) O.use_imm is_control_flow_instr_o O.ex.valid O.ex.cause')])
    if k=='D4':return sample([('','O.rs1 O.rs2 (O.op==SFENCE_VMA)'),('tvm_i=1;','O.fu (O.op==SFENCE_VMA) O.ex.valid O.ex.cause'),('priv_lvl_i=riscv::PRIV_LVL_M;', 'O.fu (O.op==SFENCE_VMA) O.ex.cause')])
    if k=='D5':
        pair="(O.ex.cause[63]?-int'(O.ex.cause[5:0]):int'(O.ex.cause[5:0])) O.ex.tval"
        return sample([('',pair),('irq_ctrl_i.sie=1;',pair),('debug_req_i=1;',pair),('debug_mode_i=1; ex_i.valid=1; ex_i.cause=12; ex_i.tval=777;',pair+' O.fu orig_instr_o')])
    if k=='D6':
        return """
        for(int pass=0;pass<2;pass++) begin
          pc_i=256; r[5]=3; r[6]=4;
          for(int turn=1;turn<=15;turn++) begin
            irq_ctrl_i.mip[7]=(pass==0 && turn>=8);
            case (pc_i)
              256:instruction_i=32'h00530333;
              260:instruction_i=32'hFFF28293;
              264:instruction_i=32'hFE029CE3;
              268:instruction_i=32'h00100073;
              default:$fatal;
            endcase
            #1;
            if(O.ex.valid) begin
              if(pass==0) begin
        """+emit('turn pc_i r[5] r[6] O.ex.cause[5:0] O.ex.tval[7:0]')+"""
              end else begin
        """+emit('turn pc_i r[6] O.ex.tval')+"""
              end
              break;
            end
            if(O.op==ADD && O.fu==ALU) begin
              if(O.rd!=0) r[O.rd]=r[O.rs1]+(O.use_imm?O.result:r[O.rs2]);
              pc_i=pc_i+4;
            end else if(O.op==NE && is_control_flow_instr_o)
              pc_i=pc_i+((r[O.rs1]!=r[O.rs2])?O.result:64'd4);
            else $fatal;
          end
        end
        """
    if k=='C1':
        trio='A G commit_lsu_o'
        return sample([('',trio),('commit_lsu_ready_i=1;',trio)])
    if k=='C2':return sample([('','A G amo_valid_commit_o wdata_o[0]'), ('amo_resp_i.ack=1;','A G commit_lsu_o flush_commit_o wdata_o[0]')])
    if k=='C3':return sample([('','csr_wdata_o G F'),('commit_drop_i=2;','A csr_wdata_o F dirty_fp_state_o'),('commit_drop_i=1;','csr_wdata_o G F dirty_fp_state_o')])
    if k=='C4':return sample([('','wdata_o[0] csr_wdata_o X.cause X.tval'),('commit_instr_i[0].ex.valid=1;','X.cause csr_wdata_o'), ('halt_i=1;', 'X.valid X.cause X.tval'), ('halt_i=0;commit_drop_i=1;','A G X.valid')])
    if k=='C5':
        return """
        for(int t=0;t<8;t++) begin
          {no_st_pending_i,shared_tlb_flush_busy_i,csr_exception_i.valid}=t[2:0];
          #1;
          n[0]+=int'(A[0]); n[1]+=int'(A[1]); n[2]+=int'(commit_csr_o && !A[0]);
          n[3]+=int'(G[0] && !A[0]); n[4]+=int'(X.valid && A[0]);
          n[5]+=int'(sfence_vma_o && !commit_csr_o); n[6]+=int'(wdata_o[0]==123);
        end
        """+emit('n[0] n[1] n[2] n[3] n[4] n[5] n[6]')
    if k=='C6':
        items=[('STORE','SW',10,0),('ALU','ADD',12,0),('FPU','FADD',20,9),('FPU','FCVT_F2I',21,18),('CSR','CSR_WRITE',32,0),('STORE','AMO_ADDD',33,0),('ALU','ADD',34,0)]
        result=''.join(f"q[{i}]='0; q[{i}].valid=1; q[{i}].fu={fu}; q[{i}].op={op}; q[{i}].result={v}; q[{i}].ex.cause={z};\n" for i,(fu,op,v,z) in enumerate(items))
        return result+"""
        head=0; flags=0; total=0; dirty=0;
        for(int t=1;t<=6;t++) begin
          commit_lsu_ready_i=(t>=2); single_step_i=(t==3); amo_resp_i.ack=(t==6);
          for(int p=0;p<2;p++)commit_instr_i[p]=(head+p<7)?q[head+p]:'0;
          #1;
          $write(" %0d",A);
          if(csr_write_fflags_o) flags+=csr_wdata_o;
          for(int p=0;p<2;p++)if(G[p] && A[p])total+=wdata_o[p];
          if(dirty_fp_state_o) dirty++;
          if(A[1] && !A[0]) $fatal;
          head+=int'(A[0])+int'(A[1]);
        end
        """+emit('flags total (7-head) dirty')
    raise ValueError(k)

def testbench():
    s=bench()+"""
    longint signed r[32];
    int n[7];
    int head,dirty;
    longint flags,total;
    scoreboard_entry_t q[7];
    initial begin
      for(int k=0;k<32;k++)r[k]=k==0?0:100+2*k;
      for(int k=0;k<7;k++)n[k]=0;
    """
    for a in cases:
        test=code(a.key)
        for ab,full in [('O','instruction_o'),('A','commit_ack_o'),('G','we_gpr_o'),('F','we_fpr_o'),('X','exception_o')]:
            test=re.sub(r'\b'+ab+r'\b',full,test)
        s+=f'init();\n$write("TEST {a.key}");\n'+a.drive+'\n'+test+'\n$display("");\n'
    s+='$finish; end\nendmodule\n'
    return s
if __name__=='__main__':
    if len(sys.argv)==1:Path('tb.sv').write_text(testbench())
    else:
        ans={v[1]:list(map(int,v[2:])) for v in (l.split() for l in Path(sys.argv[1]).read_text().splitlines()) if v and v[0]=='TEST'}
        assert {k:len(v) for k,v in ans.items()}=={q.key:q.n for q in cases}
        Path('truth.json').write_text(json.dumps(ans,indent=2))
