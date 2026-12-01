package csr_pr142_pkg;
  typedef enum logic [1:0] {U=2'd0,S=2'd1,H=2'd2,M=2'd3} PrivLvl_t;
  typedef enum logic [1:0] {FS_OFF=2'd0,FS_INITIAL=2'd1,FS_CLEAN=2'd2,FS_DIRTY=2'd3} FS_t;
  typedef struct packed {logic uie; logic mie; logic upie; logic mpie; PrivLvl_t mpp; logic mprv;} Status_t;
  typedef enum logic [11:0] {CSR_ZERO=12'd0,CSR_ONE=12'd1,CSR_MID=12'd2748,CSR_LAST=12'd4095} csr_num_e;
  localparam logic signed [31:0] MHPMCOUNTER_WIDTH=64;
endpackage
module csr_local_pr142 import csr_pr142_pkg::*; #(
  parameter logic signed [31:0] FPU=0, ZFINX=0, COREV_PULP=0
)(
  input Status_t mstatus_q,
  input FS_t mstatus_fs_q,
  input PrivLvl_t priv_lvl_q,
  input csr_num_e csr_addr_i,
  input logic [31:0][63:0] mhpmcounter_q,
  input logic csr_access_ex,
  input logic [31:0] alu_operand_b_ex,
  output logic [31:0] status_o,counter_o,privilege_o,
  output csr_num_e csr_addr_int
);
  always_comb begin
    status_o = {((FPU==1)&&(ZFINX==0)) ? ((mstatus_fs_q==FS_DIRTY)?1'b1:1'b0):1'b0,
                13'd0,mstatus_q.mprv,2'b0,
                ((FPU==1)&&(ZFINX==0)) ? mstatus_fs_q:FS_OFF,mstatus_q.mpp,3'b0,
                mstatus_q.mpie,2'b0,mstatus_q.upie,mstatus_q.mie,2'b0,mstatus_q.uie};
    counter_o = (MHPMCOUNTER_WIDTH==64) ? mhpmcounter_q[csr_addr_i[4:0]][63:32] : '0;
    privilege_o = !COREV_PULP ? 32'd0 : {30'd0,priv_lvl_q};
  end
  assign csr_addr_int = csr_num_e'(csr_access_ex ? alu_operand_b_ex[11:0] : '0);
endmodule
