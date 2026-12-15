package choices;
  typedef enum logic [1:0] { LOW = 2'd1 } lo_t;
  typedef enum logic [1:0] { HIGH = 2'd2 } hi_t;
  localparam logic [1:0] BASE = LOW;
  localparam logic [1:0] A = BASE;
  localparam logic [1:0] B = HIGH;
  localparam logic [1:0] DEAD = A;
endpackage

module rq_active(output wire [1:0] q);
`ifdef SELECT_B
  localparam bit UseB = 1;
`else
  localparam bit UseB = 0;
`endif
  if (UseB) begin : selected_b
    assign q = choices::B;
  end else begin : selected_a
    assign q = choices::A;
  end
endmodule
