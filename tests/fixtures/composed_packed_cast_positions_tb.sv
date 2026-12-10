module composed_packed_cast_positions_tb;
    logic [6:3] a;
    logic [0:3] b;
    logic [2:0] idx;
    logic signed [7:0] sign_wide;
    logic [7:0] zero_wide;
    logic [1:0] trimmed;
    logic dynamic_bit;
    int word, signed_value;

    composed_packed_cast_positions dut (.*);
    initial begin
        idx = 3;
        for (int i = 0; i < 16; i++) begin
            for (int j = 0; j < 16; j++) begin
                a = 4'(i);
                b = 4'(j);
                #1;
                word = ((i / 2) % 4) * 2 + ((j / 2) % 2);
                signed_value = word >= 4 ? word - 8 : word;
                if (sign_wide !== 8'(signed_value) || zero_wide !== 8'(word) || trimmed !== 2'((j / 2) % 4))
                    $fatal(1, "unexpected outputs for %d %d", i, j);
                $display("POSITIONS %0d %0d %0d %0d %0d", i, j, unsigned'(sign_wide), zero_wide, trimmed);
            end
        end
        $finish;
    end
endmodule
