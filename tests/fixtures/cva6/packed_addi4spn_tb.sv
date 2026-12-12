module packed_addi4spn_tb;
    logic [31:0] instr_i, instr_o;
    logic illegal_instr_o, is_macro_instr_o, is_compressed_o, is_zcmt_instr_o;

    rtlprep_cva6_compressed_decoder dut (.*);
    initial begin
        for (int payload = 0; payload < 256; payload++) begin
            for (int regno = 0; regno < 8; regno++) begin
                instr_i = (payload << 5) | (regno << 2);
                #1;
                $display("ADDI4SPN %h %h %b %b", instr_i, instr_o, is_compressed_o, illegal_instr_o);
            end
        end
        $finish;
    end
endmodule
