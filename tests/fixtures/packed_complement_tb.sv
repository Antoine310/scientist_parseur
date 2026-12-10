module packed_complement_tb;
    logic [6:3] a;
    logic [0:3] b;
    logic [7:0] joined;
    logic [6:3] arithmetic;
    packed_complement dut (.*);
    initial begin
        for (int i = 0; i < 16; i++) begin
            for (int j = 0; j < 16; j++) begin
                a = 4'(i);
                b = 4'(j);
                #1;
                $display("COMPLEMENT %h %h %h", a, b, joined);
            end
        end
        $finish;
    end
endmodule
