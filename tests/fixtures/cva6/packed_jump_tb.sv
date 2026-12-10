module packed_jump_tb;
    logic [31:0] instr_i, instr_o;
    logic illegal_instr_o, is_macro_instr_o, is_compressed_o, is_zcmt_instr_o;
    rtlprep_cva6_compressed_decoder dut (.*);
    initial begin
        for (int payload = 0; payload < 2048; payload++) begin
            instr_i = 'ha001 | (payload << 2);
            #1;
            $display("CVA6JUMP %h %h %b %b", instr_i, instr_o, is_compressed_o, illegal_instr_o);
        end
        $finish;
    end
endmodule
