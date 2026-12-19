"""Public diagnostic pairs. These fixtures never use the reserved evaluation set."""

HEADER = """module trial(input logic [1:0] sel, input logic [3:0] d,
             input logic a, b, output logic y, monitor);
logic tmp;
always_comb begin
"""
TAIL = """end
always_comb begin
  monitor = (a & b) | (^d);
end
endmodule
"""

BODIES = {
    "mux": """  case (sel)
    2'd0, 2'd2: y = a;
    2'd1: y = d[0];
    default: y = b;
  endcase
""",
    "order": """  y = d[0];
  if (a) y = d[1];
  if (b) y = d[2];
""",
    "state": """  tmp = a;
  if (b) tmp = d[2];
  y = tmp;
""",
    "wild": """  casez (sel)
    2'b1?: y = a;
    default: y = b;
  endcase
""",
}


def source(family, flip):
    body = BODIES[family]
    if flip:
        if family == "order":
            first, second, third = body.splitlines(keepends=True)
            body = first+third+second
        elif family == "state":
            body = body.replace("y = tmp;", "y = ~tmp;")
        else:
            body = body.replace("y = a;", "y = ~a;")
    return HEADER+body+TAIL
