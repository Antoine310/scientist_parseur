module scalar_control_leaf_pr128 #(
    parameter logic signed [31:0] CFG=0, APU=0, FPU=0, ZFINX=0
)(
    input logic a,b,c,d,
    input logic [1:0] bits_i,
    output logic [4:0] events,
    output logic fregs
);
    assign events[0] = CFG ? a : 1'b0;
    assign events[1] = !APU ? 1'b0 : (a && !b);
    assign events[2] = !APU ? 1'b0 : c;
    assign events[3] = !APU ? 1'b0 : (b && !c);
    assign events[4] = !APU ? 1'b0 : d;
    assign fregs = ((FPU==1) & (ZFINX==0)) ?
                   ((a && bits_i[0]) || (b && bits_i[1])) : 1'b0;
endmodule

module scalar_control_pr128 #(
    parameter logic signed [31:0] OFF=0, ON=1
)(
    input logic a,b,c,d,
    input logic [1:0] bits_i,
    input logic [31:0] pc, value_i,
    output logic [4:0] off_events,on_events,
    output logic off_fregs,on_fregs,trigger_match,stall
);
    localparam logic signed [31:0] APU_OFF=(OFF==1)?1:0;
    localparam logic signed [31:0] APU_ON=(ON==1)?1:0;
    scalar_control_leaf_pr128 #(.CFG(OFF),.APU(APU_OFF),.FPU(OFF),.ZFINX(OFF))
        u_off(.a(a),.b(b),.c(c),.d(d),.bits_i(bits_i),.events(off_events),.fregs(off_fregs));
    scalar_control_leaf_pr128 #(.CFG(ON),.APU(APU_ON),.FPU(ON),.ZFINX(OFF))
        u_on(.a(a),.b(b),.c(c),.d(d),.bits_i(bits_i),.events(on_events),.fregs(on_fregs));
    assign trigger_match = a & (pc[31:0] == value_i[31:0]);
    assign stall = b & ((c & (bits_i[1]==1'b1)) | d);
endmodule
