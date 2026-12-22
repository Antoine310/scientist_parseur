"""Small independent elaborations. No benchmark inputs or generated files."""
import json

import pytest

slang = pytest.importorskip("pyslang")
if slang.__version__ != "12.1.0":
    pytest.skip("requires hierarchy extra", allow_module_level=True)

from rtlprep import effects_v2 as effects


def render(tmp_path, source, instance="top", **kw):
    (tmp_path / "input.sv").write_text(source, encoding="utf-8")
    manifest = tmp_path / "design.json"
    manifest.write_text(json.dumps({"top": "top", "sources": ["input.sv"]}))
    return effects.run(manifest, instance, **kw)


@pytest.mark.parametrize("names", [("lhs", "rhs"), ("rhs", "lhs")])
def test_packed_field_order_and_nested_type(tmp_path, names):
    p = render(tmp_path, f"""
    typedef struct packed {{logic [1:0] {names[0]}, {names[1]};}} pair;
    typedef struct packed {{pair sub; logic flag;}} record_t;
    module top(input record_t data, output logic y);
      assign y=data.sub.lhs[1];
    endmodule""")
    assert f"data{{sub[4:1]{{{names[0]}[3:2],{names[1]}[1:0]}},flag[0]}}" in p.view
    assert p.report["ports"][0]["bits"] == 5
    assert "data.sub.lhs[1]" in effects.decode(p.view)


@pytest.mark.parametrize(("axis", "bits"), [("3:0", "2:0"), ("0:3", "11:9"), ("-1:2", "8:6")])
def test_nonstandard_packed_dimension(tmp_path, axis, bits):
    p = render(tmp_path, f"""
    module top(input logic [{axis}][2:0] lane, output [2:0] y);
      assign y=lane[0];
    endmodule""")
    assert f"lane[{axis}][2:0] (index 0=bits {bits})" in p.view


def test_body_parameters_are_per_instance(tmp_path):
    src = """module leaf(a,b);
    parameter H=5;
    localparam N=1<<H;
    input a; output b; assign b=a;
    endmodule
    module top(input t,output u,v);
    leaf #(.H(2)) m(t,u); leaf #(.H(4)) n(t,v);
    endmodule"""
    a, b = [render(tmp_path, src, "top." + key) for key in ("m", "n")]
    assert "H=2" in a.view and "N=4" in a.view
    assert "H=4" in b.view and "N=16" in b.view
    assert render(tmp_path, src).report["children"] == ["top.m", "top.n"]


def test_unknown_guard_and_priority_order(tmp_path):
    p = render(tmp_path, """module top(input c, input [3:0] d, output logic [3:0] q);
    always_ff @(posedge c) begin
      q<=d;
      if(1'bx) q[2:1]<=0;
    end endmodule""")
    block = p.report["control"]["members"][0]
    assert block["event"] == "@(posedge c)"
    a, b = block["body"]["sequence"]
    assert a["scheduled"] and b["test"] == "1'bx" and b["yes"]["lhs"] == "q[2:1]"
    assert a["byte"] < b["yes"]["byte"]
    assert "1'bx" in effects.decode(p.view)
    with pytest.raises(ValueError):
        effects.decode("not an effects view")


def test_generate_has_multiple_values_at_one_site(tmp_path):
    p = render(tmp_path, """module top(input a,output logic [2:0] y);
    for(genvar j=0;j<3;j++) begin
      always_comb if(j==0) y[j]=a; else y[j]=!a;
    end endmodule""")
    assert "if(j==0)" in p.view


@pytest.mark.parametrize(("bounds", "offset", "width", "want"), [
    ("11:0", 2, 8, "payload[9:2]"), ("0:11", 1, 4, "payload[7:10]"),
    ("18:3", 5, 1, "payload[8]"), ("11:0", 7, 8, "payload>>7"),
])
def test_shift_into_smaller_port(tmp_path, bounds, offset, width, want):
    src = f"""module top(input [{bounds}] payload,output [{width-1}:0] result);
    assign result=payload>>{offset}; endmodule"""
    p = render(tmp_path, src)
    assert want in effects.decode(p.view)
    assert ">>" in render(tmp_path, src, propagate=False).view
    assert p.report["writes"][0]["bits"] == width


def test_signed_explicit_cast_call_and_register_boundaries(tmp_path):
    p = render(tmp_path, """module top(input c,input signed [11:0] a,input [11:0] b,
    output logic [3:0] y,z,t,u);
    function automatic logic [11:0] adder(input [11:0] v); return v+1; endfunction
    logic [5:0] q;
    always_ff @(posedge c) q<=b;
    assign y=a>>>2;
    assign z=adder(b)>>2;
    assign t=5'(b)>>1;
    assign u=q>>2;
    endmodule""")
    sv = effects.decode(p.view)
    for fragment in ("a>>>2", "adder(b)>>2", "5'(b)>>1", "u=q[5:2]", "q<=b[5:0]"):
        assert fragment in sv


def test_affine_copies_require_every_lane(tmp_path):
    src = """module top(input [12:0] u, output [7:0] v);
    assign v[1:0]=u[1:0]; assign v[3:2]=u[4:3];
    assign v[5:4]=u[7:6]; assign v[7:6]=u[10:9]; endmodule"""
    p = render(tmp_path, src)
    assert "3*i+:2" in effects.decode(p.view)
    assert "genvar" not in render(tmp_path, src.replace("7:6];", "8:7];")).view


def test_ordered_partial_and_concurrent_writes(tmp_path):
    p = render(tmp_path, """module top(input c,d,e,output reg [1:0] a,output reg b);
    always @(posedge c) begin a<=0; if(e) a[0]<=d; end
    always @(negedge c) begin b=d; if(e) b=0; end
    endmodule""")
    x, y = p.report["state_updates"]
    assert x["event"] != y["event"]
    assert [(w["order"], w["lhs"], w["scheduled"]) for w in x["updates"]] == [
        (0, "a", True), (1, "a[0]", True)]
    assert [w["scheduled"] for w in y["updates"]] == [False, False]
    assert x["updates"][1]["guards"] == [{"arm": "yes", "test": "e"}]
    assert "at earliest" not in p.view


def test_delay_requires_an_uninterrupted_nba_chain(tmp_path):
    src = """module top(input wire c,clear,d,inhibit,output logic y);
    logic [2:0] pipeline;
    always @(posedge c) begin
      if(clear) begin pipeline<=0; y<=0; end
      else begin pipeline<={d,pipeline[2:1]}; y<=pipeline[0]&~inhibit; end
    end endmodule"""
    p = render(tmp_path, src)
    assert "d@n" in p.view and "y@n+3" in p.view
    assert "at earliest" not in render(tmp_path, src.replace("pipeline<=", "pipeline=")).view
    assert "at earliest" not in render(tmp_path, src.replace("y<=pipeline", "if(d) y<=pipeline")).view


def test_hierarchical_external_read_prevents_renaming(tmp_path):
    p = render(tmp_path, """module leaf(input a);
      logic internal_value; assign internal_value=a;
    endmodule
    module top(input x,output y);
      leaf dut(x); assign y=dut.internal_value;
    endmodule""", "top.dut")
    assert "internal_value" in effects.decode(p.view)


def test_parameter_must_not_overwrite_selected_signal(tmp_path):
    p = render(tmp_path, """module top #(parameter OPT=1)(input a,output b);
      assign b=OPT?a:1'b0; endmodule""")
    assert "assign b=a;" in effects.decode(p.view)


def test_tuples_preserve_late_single_field_update(tmp_path):
    src = """module top(input c,clear,go,input [3:0] a,input b,
    output [3:0] x,output y);
    reg [3:0] data_reg;
    reg flag_reg;
    always @(posedge c) begin
      if(go) begin data_reg<=a; flag_reg<=b; end
      if(clear) flag_reg<=0;
    end
    assign x=data_reg; assign y=flag_reg;
    endmodule"""
    p = render(tmp_path, src)
    sv = effects.decode(p.view)
    assert sv.index("<={a,b}") < sv.index("if(clear)")
    assert any(d["reason"] == "parallel word" for d in p.report["decisions"])
    for other in (src.replace("input b,", "input [1:0] b,"),
                  src.replace("flag_reg<=b", "if(b) flag_reg<=b")):
        assert "<={a,b}" not in effects.decode(render(tmp_path, other).view)


def test_dead_storage_keeps_calls_and_port_drivers(tmp_path):
    p = render(tmp_path, """module top(input clk, a, output wire y);
    function automatic logic side(input logic b); return ~b; endfunction
    reg dead_reg, separate;
    reg call_reg;
    reg not_used;
    always @(posedge clk) begin
      not_used<=a; call_reg<=side(a); separate<=a;
    end
    assign y=separate;
    endmodule""")
    sv = effects.decode(p.view)
    assert "side(a)" in sv and "assign y=" in sv
    assert any(d["reason"] == "private cell without reads" for d in p.report["decisions"])


def test_grouped_output_names_and_nonansi_port_widths(tmp_path):
    p = render(tmp_path, """module top(input a,output channel_d,channel_l,channel_v);
      assign channel_d=a; assign channel_l=0; assign channel_v=a;
    endmodule""")
    assert "out channel_{" in p.view
    assert "assign channel_d=a;" in effects.decode(p.view)
    q = render(tmp_path, """module top(c,a,y);
    parameter N=5;
    input wire c; input wire [N-1:0] a; output reg [N-1:0] y;
    always @(posedge c) y<=a;
    endmodule""")
    assert "output reg[4:0] y;" in effects.decode(q.view)


def test_repeated_effects_keep_cumulative_order(tmp_path):
    src = """module top(input a,b,c,d, output logic p,q,r,s,t);
    always_comb begin
    p=0; q=0; r=0; s=0; t=0;
    if(a) begin p=1; q=1; r=1; s=1; t=1; end
    if(b) begin p=1; q=1; r=1; s=1; t=1; end
    if(c) begin p=1; q=1; r=1; s=1; t=1; end
    if(d) begin p=0; q=1; r=1; s=1; t=1; end
    end endmodule"""
    p = render(tmp_path, src)
    sv = effects.decode(p.view)
    assert "§1" in p.view
    assert sv.index("if(a)") < sv.index("if(d)") < sv.rindex("p=0;")
    assert sv == effects.decode(render(tmp_path, src, guards=False).view)
    swapped = src.replace("if(a)", "if(x)").replace("if(d)", "if(a)").replace("if(x)", "if(d)")
    assert render(tmp_path, swapped).view != p.view


def test_decisive_guard_only_in_boolean_context(tmp_path):
    p = render(tmp_path, """module top #(parameter bit EN=1)(input a,output logic b,output z);
      always_comb if(EN&&a) b=1; else b=0;
      assign z=EN&&a;
    endmodule""")
    sv = effects.decode(p.view)
    assert "if(a)" in sv and "z=EN&&a;" in sv


def test_child_policy_and_separate_clocks(tmp_path):
    src = """module leaf #(parameter bit BYPASS=1)(input d,ck,output logic q);
      if(BYPASS) begin always_comb q=d; end
      else begin always_ff @(posedge ck) q<=d; end
    endmodule
    module top(input x,c,output u,v);
      leaf #(.BYPASS(0)) x0(x,c,u);
      leaf #(.BYPASS(1)) x1(x,c,v);
    endmodule"""
    p = render(tmp_path, src)
    local, a, b = p.view.split("\nDEPENDENCY ")
    assert "d=x" in a and "ck=c" in a and "q=u" in a
    assert "@+ck" in a and "@+ck" not in b
    assert "q=d;" in b and "q<=d;" in a
    assert effects.decode(local) == effects.decode(p.view)
    assert len(p.report["dependencies"]) == 2


def test_requests_are_paired_with_their_clocked_copies(tmp_path):
    source = """module top(input c,s,t,a,b,output u,v);
    reg word_a = 0;
    reg word_b = 0;
    reg condition_x;
    reg condition_y;
    reg transfer_left;
    reg transfer_right;
    always @* begin
      condition_x=s; condition_y=t; transfer_left=0; transfer_right=0;
      if(condition_x) begin transfer_left=1; end
      if(condition_y) begin transfer_right=1; end
    end
    always @(posedge c) begin
      if(transfer_left) begin word_a<=a; word_b<=b; end
      else if(transfer_right) begin word_a<=b; word_b<=a; end
    end
    assign u=word_a; assign v=word_b;
    endmodule"""
    p = render(tmp_path, source)
    assert "⇒request" in p.view and "take " in p.view
    assert " else " in p.view and p.view.count("⇒{") == 2
    assert effects.decode(p.view) == effects.decode(render(tmp_path, source, transitions=False).view)
    # An additional consumer prevents hiding a request signal.
    alternate = source.replace("u=word_a;", "u=word_a & transfer_left;")
    assert "⇒" not in render(tmp_path, alternate).view


def test_port_prefixes_and_distinct_initial_state(tmp_path):
    src = """module top(input bus_clk,bus_a,bus_b,bus_c,output q);
    reg first_bit=0;
    reg other_bit=0;
    reg last_bit=0, spare_bit;
    always @(posedge bus_clk) begin
      first_bit<=bus_a; other_bit<=bus_b; last_bit<=bus_c;
      if(bus_a) begin first_bit<=0; other_bit<=0; end
      spare_bit<=bus_b;
    end
    assign q=(first_bit & other_bit) | (last_bit & spare_bit);
    endmodule"""
    p = render(tmp_path, src)
    assert "bus_{" in p.view and "reg(0)" in p.view and "=X" in p.view
    assert effects.decode(p.view) == effects.decode(render(tmp_path, src, transitions=False).view)
    assert "reg(0)" not in render(tmp_path, src.replace("last_bit=0", "last_bit=1")).view


def test_constant_slice_requires_one_elaborated_value(tmp_path):
    source = """module top #(parameter int W=4)(input [7:0] a, output [3:0] y);
      assign y=~a[W-1:0];
    endmodule"""
    assert "a[3:0]" in effects.decode(render(tmp_path, source).view)
    varying = """module top(input [7:0] a, output [3:0] y);
      for(genvar t=0;t<4;t++) assign y[t]=~a[t+1+:1];
    endmodule"""
    assert "t+1" in effects.decode(render(tmp_path, varying).view)


def test_table_keeps_reset_priority_and_unknown_selector_default(tmp_path):
    source = """module top(input c,r,a,b,output reg [2:0] q);
      initial q=0;
      always @(posedge c) if(r) q<=0;
      else case({a,b})
        2'b01: q<=q+1;
        2'b10: q<=q-1;
        default: begin end
      endcase
    endmodule"""
    p = render(tmp_path, source)
    assert "(init=0)<=if(r) 0 else case" in p.view and "default:hold;" in p.view
    assert effects.decode(p.view) == effects.decode(render(tmp_path, source, rules=False).view)
    for variant in (source.replace("case(", "casez("), source.replace("q<=q-1;", "q[0]<=b;"),
                    source.replace("posedge c", "posedge c or posedge r")):
        assert "(init=" not in render(tmp_path, variant).view


def test_last_wins_requires_single_assignment_per_mask(tmp_path):
    src = """module top(input [7:0] mask, input [7:0] alt, output logic [2:0] a,b);
    always_comb begin
      a=0; b=0;
      for(int unsigned j=0;j<8;j++) begin
        if(mask[j]) begin a=j; end
        if(alt[j]) begin b=j; end
      end
    end endmodule"""
    p = render(tmp_path, src)
    assert "last uint j=0..<8" in p.view
    assert effects.decode(p.view) == effects.decode(render(tmp_path, src, rules=False).view)
    assert "last uint" not in render(tmp_path, src.replace("b=j;", "a=j;")).view


def test_memory_direction_and_unread_tap(tmp_path):
    src = """module top #(parameter integer W=5, DEPTH=3)
    (input a, input [W-1:0] d, output [W-1:0] y);
    logic [W-1:0] memory [1:DEPTH];
    logic [2:0] inspect_value;
    assign inspect_value=d[4:2];
    always @(posedge a) memory[1]<=d;
    assign y=memory[1];
    endmodule"""
    p = render(tmp_path, src)
    sv = effects.decode(p.view)
    assert "[4:0] memory[1:3]" in sv and "d[4:2]" not in sv
    assert "d[4:2]" in effects.decode(render(tmp_path, src.replace(
        "assign y=memory[1];", "assign y={memory[1][1:0],inspect_value};")).view)


def test_child_only_inherits_identical_input_layout(tmp_path):
    source = """module unit(input a,b,input [2:0] d,output y);
      assign y=a | b | d[0];
    endmodule
    module top(input a,b,input [2:0] d,output y);
      unit u(a,b,d,y);
    endmodule"""
    p = render(tmp_path, source)
    assert "IN from parent pins" in p.view
    different = source.replace("unit u(a,b,d,y);", "unit u(b,a,d,y);")
    assert "IN from parent pins" not in render(tmp_path, different).view


@pytest.mark.parametrize("event", ["always @*", "always @(*)", "always_comb"])
def test_dead_write_cannot_remove_implicit_sensitivity(tmp_path, event):
    p = render(tmp_path, f"""module top(input a,output reg y);
      reg trigger_only;
      {event} begin trigger_only=a; y=1; end
    endmodule""")
    assert "=a;" in effects.decode(p.view)
    assert not any(d["reason"] == "private cell without reads" for d in p.report["decisions"])


def test_literal_concatenation_keeps_unknown_bits(tmp_path):
    p = render(tmp_path, """module top(input a,output [7:0] y);
      assign y=a ? {4'b0010,4'b0001} : {4'b000x,4'b0001};
    endmodule""")
    sv = effects.decode(p.view)
    assert "8'd33" in sv and "{4'b000x,4'b0001}" in sv


def test_output_alias_and_corresponding_columns(tmp_path):
    src = """module top(input clk, input d, input g, output bus_port_ready,output q);
      reg stage_left,stage_right;
      assign bus_port_ready=stage_left;
      always @(posedge clk) begin
        stage_left<=d; stage_right<=g;
      end
      assign q=bus_port_ready|stage_right;
    endmodule"""
    p = render(tmp_path, src)
    assert "out bus_port_ready(" in p.view
    assert "<=d,g;" in p.view
    assert "assign bus_port_ready=" in effects.decode(p.view)
    assert effects.decode(p.view) == effects.decode(render(tmp_path, src, sampling=False).view)


def test_reuse_parent_input_with_alias_is_independently_decodable(tmp_path):
    p = render(tmp_path, """module unit(input x,y, input data_bus_value,output q);
      assign q=x ? (data_bus_value & y) : data_bus_value;
    endmodule
    module top(input x,y, input data_bus_value,output q,output extra);
      unit u(x,y,data_bus_value,q);
      assign extra=data_bus_value;
    endmodule""")
    child = p.view.split("\nDEPENDENCY ")[1].split("\n", 1)[1]
    assert "IN from parent pins" in child
    assert effects.decode(child).count("data_bus_value") == 2


def test_packed_configuration_requires_all_uses_to_be_resolved(tmp_path):
    source = """typedef struct packed {
      logic [159:0] reserved;
      logic [7:0] limit;
    } settings_t;
    module top #(parameter settings_t CONFIGURATION={160'b0,8'd19})
    (input [7:0] d, output q, output p);
      assign q=(d<CONFIGURATION.limit);
      assign p=(d==CONFIGURATION.limit);
    endmodule"""
    p = render(tmp_path, source)
    assert p.report["parameters"]["CONFIGURATION.limit"] == "19"
    assert not p.report["external_parameters"]
    assert "=CONFIGURATION.limit" in p.view and "=19" in p.view
    assert effects.decode(p.view) == effects.decode(render(tmp_path, source, context=False).view)
    for expr in ("|CONFIGURATION", "|CONFIGURATION.reserved", "CONFIGURATION.limit[1]"):
        other = render(tmp_path, source.replace("(d==CONFIGURATION.limit)", expr))
        assert "EXTERNAL CONFIGURATION" in other.view


@pytest.mark.parametrize("event", ["posedge c or negedge rst", "negedge rst or posedge c"])
def test_async_rule_only_when_the_same_scalar_clears_the_state(tmp_path, event):
    source = f"""module top(input c, rst, d, other, output logic y);
    logic stage;
    assign stage=other|d;
    always_ff @({event}) begin
        if(!rst) begin y<=0; end
        else begin y<=stage; end
    end endmodule"""
    p = render(tmp_path, source)
    assert "async(!rst)" in p.view and "stage←" in p.view
    assert effects.decode(p.view) == effects.decode(render(tmp_path, source, context=False).view)
    assert "async(" not in render(tmp_path, source.replace("if(!rst)", "if(other)")).view
    assert "async(" not in render(tmp_path, source.replace("y<=0;", "y<=d;")).view


def test_a_declaration_initializer_is_not_a_continuous_driver(tmp_path):
    source = """module top(input x,output y);
      logic i=x;
      assign y=i;
    endmodule"""
    p = render(tmp_path, source)
    assert "←" not in p.view and "logic i=x;" in effects.decode(p.view)
