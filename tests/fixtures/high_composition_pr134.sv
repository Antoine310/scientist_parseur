module high_composition_pr134 (
  input logic LoadEn_S, OpBSign_SI, OpBIsZero_SI, ResInv_SP,
  input logic CompInv_SP, ResRegEn_S, ABComp_S,
  input logic [1:0] OpCode_SI,
  input logic [31:0] OpA_DI, OpB_DI, BReg_DP, ResReg_DP,
  output logic PmSel_S, ResInv_SN,
  output logic [31:0] BMux_D, ResReg_DN
);
  assign PmSel_S = LoadEn_S & ~(OpCode_SI[0] & (OpA_DI[$high(OpA_DI)] ^ OpBSign_SI));
  assign BMux_D = LoadEn_S ? OpB_DI : {CompInv_SP, BReg_DP[$high(BReg_DP):1]};
  assign ResInv_SN = LoadEn_S ? ((~OpBIsZero_SI | OpCode_SI[1]) & OpCode_SI[0] &
                                 (OpA_DI[$high(OpA_DI)] ^ OpBSign_SI)) : ResInv_SP;
  assign ResReg_DN = LoadEn_S ? '0 : (ResRegEn_S ?
                      {ABComp_S, ResReg_DP[$high(ResReg_DP):1]} : ResReg_DP);
endmodule
