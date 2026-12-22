"""Fixed local reference equations and binary input harnesses. No priority compiler import."""
from scripts.lot4_oracles import forwarding, FWD_SIM

# Keys, original input slice, process line interval, input bits and target shapes.
# Each output is (number of addressable cells, bits per cell).
CASES = {
    "fwd": ("core/issue_read_operands.sv", 536, 547, 873,
            {"fwd_res": (8, 64), "fwd_res_valid": (8, 1)}),
    "ptr": ("core/scoreboard.sv", 277, 280, 8, {"issue_pointer_n": (1, 3)}),
    "mux": ("rtl/cv32e40p_controller.sv", 1393, 1430, 10,
            {f"operand_{n}_fw_mux_sel_o": (1, 2) for n in "abc"}),
    "down": ("down.sv", 2, 6, 11, {"pick": (1, 2)}),
}

DOWN = """module down(input logic [2:0] en, input logic [2:0][1:0] bus, input logic [1:0] idle, output logic [1:0] pick);
always_comb begin
  pick = idle;
  for (int j=2; j>=0; j--)
    if (en[j]) pick = bus[j];
end
endmodule
"""

PRELUDE = {
    "ptr": """
 logic [1:0][2:0] issue_pointer;
 logic num_issue, flush_i;
 assign {flush_i,num_issue,issue_pointer}=bits;
 logic [2:0] issue_pointer_n;
""",
    "mux": """
 logic regfile_we_wb_i, reg_d_wb_is_reg_a_i, reg_d_wb_is_reg_b_i, reg_d_wb_is_reg_c_i;
 logic regfile_alu_we_fw_i, reg_d_alu_is_reg_a_i, reg_d_alu_is_reg_b_i, reg_d_alu_is_reg_c_i;
 logic data_misaligned_i, mult_multicycle_i;
 assign {regfile_we_wb_i,reg_d_wb_is_reg_a_i,reg_d_wb_is_reg_b_i,reg_d_wb_is_reg_c_i,
         regfile_alu_we_fw_i,reg_d_alu_is_reg_a_i,reg_d_alu_is_reg_b_i,reg_d_alu_is_reg_c_i,
         data_misaligned_i,mult_multicycle_i}=bits;
 localparam logic [1:0] SEL_REGFILE=0, SEL_FW_EX=1, SEL_FW_WB=2;
 logic [1:0] operand_a_fw_mux_sel_o, operand_b_fw_mux_sel_o, operand_c_fw_mux_sel_o;
""",
    "down": """
 logic [2:0] en;
 logic [2:0][1:0] bus;
 logic [1:0] idle, pick;
 assign {en,bus,idle}=bits;
""",
}

EXPECTED = {
    "ptr": "issue_pointer_n == (bits[7] ? 3'd0 : (bits[6] ? bits[5:3] : bits[2:0]))",
    "down": "pick == (en[0] ? bus[0] : en[1] ? bus[1] : en[2] ? bus[2] : idle)",
    # WB is below EX. Misalignment forces A and B, and inhibits the multiply override on C.
    "mux": """(operand_a_fw_mux_sel_o == ((bits[1] || (bits[5] && bits[4])) ? 2'd1 :
                                         (bits[9] && bits[8]) ? 2'd2 : 2'd0)) &&
              (operand_b_fw_mux_sel_o == (bits[1] ? 2'd0 : (bits[5] && bits[3]) ? 2'd1 :
                                         (bits[9] && bits[7]) ? 2'd2 : 2'd0)) &&
              (operand_c_fw_mux_sel_o == (((!bits[1] && bits[0]) || (bits[5] && bits[2])) ? 2'd1 :
                                         (bits[9] && bits[6]) ? 2'd2 : 2'd0))""",
}


def harness(key: str, original: str, model: str) -> str:
    """Compare original with manual and generated equations in the same valuation."""
    if key == "fwd":
        base = forwarding(original)
        return base.replace("assign ok=&correct;", model+"\n assign ok=(&correct) && generated_ok;")
    width = CASES[key][3]
    return (f"module local_{key}(input logic [{width-1}:0] bits, output logic ok);\n"
            + PRELUDE[key]+original+"\n"+model+"\n"
            + f" assign ok=({EXPECTED[key]}) && generated_ok;\nendmodule\n")


def simulation(key: str) -> str:
    if key == "fwd":
        return FWD_SIM
    width = CASES[key][3]
    return f"""module tb;
 logic [{width-1}:0] bits;
 wire ok;
 local_{key} dut(.*);
 initial begin
  for (int i=0; i<{1 << width}; i++) begin
    bits=i[{width-1}:0];
    #1;
    if(ok!==1) $fatal(1,"{key} input=%d",i);
  end
  $display("PASS {key} {1 << width}");
  $finish;
 end
endmodule
"""
