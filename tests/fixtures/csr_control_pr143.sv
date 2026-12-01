package csr_pr143_pkg;
  typedef enum logic [11:0] {
    CSR_ZERO=12'h000,
    CSR_MHPMEVENT3=12'h323,
    CSR_MHPMEVENT4=12'h324,
    CSR_MHPMEVENT5=12'h325,
    CSR_MHPMEVENT6=12'h326,
    CSR_MHPMEVENT7=12'h327,
    CSR_MHPMEVENT8=12'h328,
    CSR_MHPMEVENT9=12'h329,
    CSR_MHPMEVENT10=12'h32a,
    CSR_MHPMEVENT11=12'h32b,
    CSR_MHPMEVENT12=12'h32c,
    CSR_MHPMEVENT13=12'h32d,
    CSR_MHPMEVENT14=12'h32e,
    CSR_MHPMEVENT15=12'h32f,
    CSR_MHPMEVENT16=12'h330,
    CSR_MHPMEVENT17=12'h331,
    CSR_MHPMEVENT18=12'h332,
    CSR_MHPMEVENT19=12'h333,
    CSR_MHPMEVENT20=12'h334,
    CSR_MHPMEVENT21=12'h335,
    CSR_MHPMEVENT22=12'h336,
    CSR_MHPMEVENT23=12'h337,
    CSR_MHPMEVENT24=12'h338,
    CSR_MHPMEVENT25=12'h339,
    CSR_MHPMEVENT26=12'h33a,
    CSR_MHPMEVENT27=12'h33b,
    CSR_MHPMEVENT28=12'h33c,
    CSR_MHPMEVENT29=12'h33d,
    CSR_MHPMEVENT30=12'h33e,
    CSR_MHPMEVENT31=12'h33f
  } csr_num_e;
  typedef enum logic [3:0] {TTYPE_MCONTROL=4'd2,TTYPE_ICOUNT=4'd3,
                            TTYPE_ITRIGGER=4'd4,TTYPE_ETRIGGER=4'd5} trigger_type_e;
endpackage
module csr_control_pr143_child import csr_pr143_pkg::*; #(
    parameter logic signed [31:0] NUM_MHPMCOUNTERS=1,
    parameter logic signed [31:0] DEBUG_TRIGGER_EN=1,
    parameter logic signed [31:0] PULP_SECURE=0
)(
    input logic [31:0] mhpmcounter_write_lower,mhpmcounter_write_upper,mcountinhibit_q,
    input logic [15:0] hpm_events,
    input logic [31:0][31:0] mhpmevent_q,
    input csr_num_e csr_addr_i,
    input logic csr_we_int,exec_i,
    output logic [31:0] mhpmcounter_write_increment,
    output logic mhpmevent_we,
    output logic [31:0] tmatch_control_rdata
);
  localparam logic signed [31:0] PULP_PERF_COUNTERS=0;
  localparam logic signed [31:0] NUM_HPM_EVENTS=16;
  for (genvar wcnt_gidx=0; wcnt_gidx<32; wcnt_gidx++) begin : gen_mhpmcounter_write
    if (!PULP_PERF_COUNTERS) begin : gen_no_pulp_perf_counters
      if ((wcnt_gidx>2) && (wcnt_gidx<NUM_MHPMCOUNTERS+3)) begin : gen_mhpmcounter
        assign mhpmcounter_write_increment[wcnt_gidx] =
          !mhpmcounter_write_lower[wcnt_gidx] && !mhpmcounter_write_upper[wcnt_gidx] &&
          !mcountinhibit_q[wcnt_gidx] && (|(hpm_events & mhpmevent_q[wcnt_gidx][NUM_HPM_EVENTS-1:0]));
      end else begin : gen_other
        assign mhpmcounter_write_increment[wcnt_gidx] = 1'b0;
      end
    end else begin : gen_disabled
      assign mhpmcounter_write_increment[wcnt_gidx] = 1'b0;
    end
  end
  assign mhpmevent_we = csr_we_int & (
    (csr_addr_i == CSR_MHPMEVENT3) ||
    (csr_addr_i == CSR_MHPMEVENT4) ||
    (csr_addr_i == CSR_MHPMEVENT5) ||
    (csr_addr_i == CSR_MHPMEVENT6) ||
    (csr_addr_i == CSR_MHPMEVENT7) ||
    (csr_addr_i == CSR_MHPMEVENT8) ||
    (csr_addr_i == CSR_MHPMEVENT9) ||
    (csr_addr_i == CSR_MHPMEVENT10) ||
    (csr_addr_i == CSR_MHPMEVENT11) ||
    (csr_addr_i == CSR_MHPMEVENT12) ||
    (csr_addr_i == CSR_MHPMEVENT13) ||
    (csr_addr_i == CSR_MHPMEVENT14) ||
    (csr_addr_i == CSR_MHPMEVENT15) ||
    (csr_addr_i == CSR_MHPMEVENT16) ||
    (csr_addr_i == CSR_MHPMEVENT17) ||
    (csr_addr_i == CSR_MHPMEVENT18) ||
    (csr_addr_i == CSR_MHPMEVENT19) ||
    (csr_addr_i == CSR_MHPMEVENT20) ||
    (csr_addr_i == CSR_MHPMEVENT21) ||
    (csr_addr_i == CSR_MHPMEVENT22) ||
    (csr_addr_i == CSR_MHPMEVENT23) ||
    (csr_addr_i == CSR_MHPMEVENT24) ||
    (csr_addr_i == CSR_MHPMEVENT25) ||
    (csr_addr_i == CSR_MHPMEVENT26) ||
    (csr_addr_i == CSR_MHPMEVENT27) ||
    (csr_addr_i == CSR_MHPMEVENT28) ||
    (csr_addr_i == CSR_MHPMEVENT29) ||
    (csr_addr_i == CSR_MHPMEVENT30) ||
    (csr_addr_i == CSR_MHPMEVENT31)
  );
  if (DEBUG_TRIGGER_EN) begin : gen_trigger_regs
    logic tmatch_control_exec_q;
    assign tmatch_control_exec_q = exec_i;
    assign tmatch_control_rdata = {TTYPE_MCONTROL,1'b1,6'b0,1'b0,1'b0,1'b0,2'b0,4'b1,
                                  1'b0,4'b0,1'b1,1'b0,1'b0,(PULP_SECURE==1),
                                  tmatch_control_exec_q,1'b0,1'b0};
  end else begin : gen_no_trigger
    assign tmatch_control_rdata = 32'd0;
  end
endmodule

module csr_control_pr143 import csr_pr143_pkg::*; #(
    parameter logic signed [31:0] NUM_MHPMCOUNTERS=1
)(
    input logic [31:0] mhpmcounter_write_lower,mhpmcounter_write_upper,mcountinhibit_q,
    input logic [15:0] hpm_events,
    input logic [31:0][31:0] mhpmevent_q,
    input csr_num_e csr_addr_i,
    input logic csr_we_int,exec_i,
    output logic [31:0] mhpmcounter_write_increment,
    output logic mhpmevent_we,
    output logic [31:0] tmatch_control_rdata
);
  localparam logic signed [31:0] DEBUG_TRIGGER_EN=1;
  localparam logic signed [31:0] PULP_SECURE=0;
  csr_control_pr143_child #(
    .NUM_MHPMCOUNTERS(NUM_MHPMCOUNTERS),
    .DEBUG_TRIGGER_EN(DEBUG_TRIGGER_EN),
    .PULP_SECURE(PULP_SECURE)
  ) dut_i (.*);
endmodule
