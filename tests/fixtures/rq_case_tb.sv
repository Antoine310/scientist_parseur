// Independent local oracle. Evaluate every selector even outside its parent arm.
module rq_case_tb;
  import riscv::*;
  logic [15:0] word_i;
  logic [3:0] quadrant, grouped, pair, split, sparse, low;
  initial begin
    for (int i = 0; i < 65536; i++) begin
      word_i = i[15:0];
      case (word_i[1:0])
        OpcodeC0: quadrant = 0;
        OpcodeC1: quadrant = 1;
        OpcodeC2: quadrant = 2;
        default: quadrant = 15;
      endcase
      case (word_i[15:13])
        OpcodeC1Addi: grouped = 0;
        OpcodeC1Addiw: grouped = 1;
        OpcodeC1Li: grouped = 2;
        OpcodeC1LuiAddi16sp: grouped = 3;
        OpcodeC1MiscAlu: grouped = 4;
        OpcodeC1J: grouped = 5;
        OpcodeC1Beqz, OpcodeC1Bnez: grouped = 6;
        default: grouped = 15;
      endcase
      case (word_i[11:10])
        0, 1: pair = 0;
        2: pair = 1;
        3: pair = 2;
        default: pair = 15;
      endcase
      split = {1'b0, word_i[12], word_i[6:5]};
      sparse = word_i[12] ? 4'd15 : {2'b0, word_i[11:10]};
      low = (word_i[4:2] >= 6) ? 4'd15 : {1'b0, word_i[4:2]};
      $display("WORD %04h %h", word_i, {quadrant, 1'b0, word_i[15:13], sparse, grouped,
                                       pair, split, low, 1'b0, word_i[15:13]});
    end
    $finish;
  end
endmodule
