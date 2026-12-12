module integral_conversion_chains_tb;
    logic plain;
    logic [2:0] narrow;
    logic signed [7:0] sign_wide;
    logic [7:0] zero_wide, signed_to_unsigned;

    integral_conversion_chains dut (.*);
    initial begin
        #1;
        if ({plain, narrow, sign_wide, zero_wide, signed_to_unsigned} !==
            {1'b1, 3'd5, 8'hff, 8'h0f, 8'hff})
            $fatal(1, "unexpected conversion outputs");
        $display("CONVERSIONS %b %0d %h %h %h", plain, narrow, sign_wide, zero_wide, signed_to_unsigned);
        $finish;
    end
endmodule
