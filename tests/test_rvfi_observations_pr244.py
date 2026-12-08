from scripts.oracle_rvfi_observations_pr244 import bench_source, unbound_reads


def test_generated_observer_preserves_the_core_hierarchy_and_adds_monitor():
    source = """module top;
    cv32e40p_core #() dut (
        .apu_gnt_i(1'b0),
        .apu_busy_o(),
        .data_we_o(we)
    );
    assign ready = dut.ex_ready;
endmodule
"""
    adapted = bench_source(source, "    assign reported = dut.rvfi_i.rvfi_valid;\n")
    assert "cv32e40p_tb_wrapper #() dut" in adapted
    assert "dut.cv32e40p_top_i.core_i.ex_ready" in adapted
    assert "dut.rvfi_i.rvfi_valid" in adapted
    assert "apu_" not in adapted


def test_read_inventory_excludes_comments_and_declarations():
    interface = """module cv32e40p_rvfi
#(parameter FPU=0
)(
    input logic clk, input logic unused, input logic read_me
);
// unused could be read by another version
wire data = read_me;
endmodule
"""
    wrapper = "cv32e40p_rvfi #(0) rvfi_i (\n.clk(clk)\n);"
    assert unbound_reads(interface, wrapper) == ["read_me"]
