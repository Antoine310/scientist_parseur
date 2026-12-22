"""Rebind to the pinned hierarchy, then simulate two real module chains in isolation."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from rtlprep.native_census import census
from rtlprep.native_ledger import require
from rtlprep.raw_anchors import source_bytes
from scripts.h19_oracle import panel
from scripts.h26_memory_reference import FILE, PARAMETERS, check_diagnostics
from scripts.h28_oracle import answers
from scripts.lot4_check import execute


LSU = "cv32e40p_core.load_store_unit_i"
SRAM = "cva6.gen_cache_wt.i_cache_subsystem.i_cva6_icache.gen_sram[0].data_sram.genblk1.data_sram"
CUTS = [SRAM+f".gen_cut[{i}].i_tc_sram_wrapper" for i in range(2)]
FILES = {"L": "rtl/cv32e40p_load_store_unit.sv", "O": "rtl/cv32e40p_obi_interface.sv",
         "S": "common/local/util/sram.sv", "T": "common/local/util/tc_sram_wrapper.sv", "M": FILE}
TAGS = {"cv32e40p": "LO", "cva6-rv64": "STM"}


def profile(stem):
    if stem == "cv32e40p":
        return {LSU: ("L", 17, 26, dict(PULP_OBI=0, DEPTH=2)),
                LSU+".data_obi_i": ("O", 19, 38, dict(TRANS_STABLE=1))}
    require(stem == "cva6-rv64", "unknown configuration")
    rows = {SRAM: ("S", 3, 21, dict(DATA_WIDTH=128, USER_WIDTH=128, USER_EN=0, NUM_WORDS=256,
                                    SIM_INIT=int.from_bytes(b"none"), OUT_REGS=0,
                                    DATA_WIDTH_ALIGNED=128, USER_WIDTH_ALIGNED=128, BE_WIDTH_ALIGNED=16))}
    for cut in CUTS:
        rows[cut] = ("T", 5, 10, {k: v for k, v in PARAMETERS.items() if k != "ImplKey"})
        rows[cut+".i_tc_sram"] = ("M", 231, 56, PARAMETERS)
    return rows


def bind(reports, root, stem):
    design, ref, _, _ = panel(reports, root, stem)
    expected, seen = profile(stem), {}

    def visit(owner, slot, kind, node, locate):
        if kind != "instance" or owner not in expected:
            return
        tag, index, line, params = expected[owner]
        require(owner not in seen and ref["files"][index] == FILES[tag]
                and node.body.name == Path(FILES[tag]).stem
                and locate(node.definition.location) == [index, line, 8], "chain binding")
        values = {}
        for param in node.body.parameters:
            if param.kind.name == "Parameter":
                value = param.value.value
                require(value is not None and not value.hasUnknown, "unknown parameter")
                values[param.name] = int(value)
        require(values == params, "instance parameters")
        seen[owner] = dict(tag=tag, parameters=values, definition=[index, line, 8])

    require(census(design, root, observe_location=visit) == ref, "native configuration drift")
    require(seen.keys() == expected.keys(), "missing instance")
    sources = {k: source_bytes(root, FILES[k], ref["configuration"]["files"][FILES[k]]) for k in TAGS[stem]}
    return sources, dict(configuration=ref["configuration_id"], instances=seen,
                         sources={k: sha256(v).hexdigest() for k, v in sources.items()})


BUS_BENCH = """module bench;
  bit clk, rst_n, grant, mis;
  wire [31:0] addr, data;
  wire [3:0] be;
  wire req;
  cv32e40p_load_store_unit #(.PULP_OBI(0)) dut(
    .clk(clk), .rst_n(rst_n), .data_req_o(req), .data_gnt_i(grant),
    .data_rvalid_i(1'b0), .data_err_i(1'b0), .data_err_pmp_i(1'b0),
    .data_addr_o(addr), .data_we_o(), .data_be_o(be), .data_wdata_o(data),
    .data_rdata_i('0), .data_we_ex_i(1'b1), .data_type_ex_i(2'b00),
    .data_wdata_ex_i(32'h11223344), .data_reg_offset_ex_i('0),
    .data_load_event_ex_i(1'b0), .data_sign_ext_ex_i('0), .data_rdata_ex_o(),
    .data_req_ex_i(1'b1), .operand_a_ex_i(32'h00001001), .operand_b_ex_i('0),
    .addr_useincr_ex_i(1'b0), .data_misaligned_ex_i(mis), .data_misaligned_o(),
    .data_atop_ex_i('0), .data_atop_o(), .p_elw_start_o(), .p_elw_finish_o(),
    .lsu_ready_ex_o(), .lsu_ready_wb_o(), .busy_o());
  initial begin
    for (int i=0; i<4; i++) begin
      rst_n=0; mis=i[1]; grant=i[0]; #2; clk=1; #2; clk=0; #2; rst_n=1; #2;
      if (dut.cnt_q !== 0) $fatal;
      $display("ROW %b%b %h %h %h %b %b", mis, grant, be, data, addr, req, dut.count_up);
    end
    $display("DONE"); $finish;
  end
endmodule
"""

MEM_BENCH = """module bench;
  bit clk, rst, req, we;
  bit [7:0] addr;
  bit [15:0] be;
  bit [127:0] data;
  wire [127:0] q;
  bit [7:0] c2, c3;
  sram #(.DATA_WIDTH(128),.USER_WIDTH(128),.USER_EN(0),.NUM_WORDS(256),
         .SIM_INIT("none"),.OUT_REGS(0)) dut(
    .clk_i(clk),.rst_ni(rst),.req_i(req),.we_i(we),.addr_i(addr),.wuser_i('0),
    .wdata_i(data),.be_i(be),.ruser_o(),.rdata_o(q));
  task automatic tick;
    #2; clk=1; #2; clk=0; #2;
  endtask
  initial begin
    for (int i=0; i<4; i++) begin
      rst=0; req=0; we=0; tick();
      rst=1; req=1; we=1; addr=8; be='1;
      data=128'h112233445566778899aabbccddeeff00; tick();
      we=0; tick(); c2=q[71:64];
      we=1; data=128'h00000000000000ff00000000000000ab;
      be='0; be[0]=i[0]; be[8]=i[1]; tick(); c3=q[71:64];
      req=0; we=0; addr=7; tick();
      $display("ROW %h %h %h %h %h", be, c2, c3, q[71:64], q[7:0]);
    end
    $display("DONE"); $finish;
  end
endmodule
"""


def check_rows(stem, rows):
    keys = answers()
    if stem == "cv32e40p":
        expected = {"00": keys["lsu0"]["values"], "01": keys["lsu2"]["alternative"],
                    "10": ["1", "22334411", "00001000", "1", "0"], "11": keys["lsu1"]["values"]}
        require(expected["00"] == keys["lsu2"]["values"], "grant zero")
    else:
        require(stem == "cva6-rv64", "foreign simulation")
        expected = {"0000": ["88", "88", "88", "00"], "0001": keys["sram0"]["values"],
                    "0100": ["88", "88", "ff", "00"], "0101": keys["sram1"]["values"]}
        require([expected["0001"], expected["0101"]] ==
                [keys["sram2"]["values"], keys["sram2"]["alternative"]], "both completions")
    require(rows == [" ".join(["ROW", k]+v) for k, v in expected.items()], "chain observation mismatch")


def simulate(stem, sources):
    require(set(sources) == set(TAGS[stem]), "incomplete chain")
    bench = BUS_BENCH if stem == "cv32e40p" else MEM_BENCH
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        names = []
        for tag in TAGS[stem]:
            name = Path(FILES[tag]).name
            (folder/name).write_bytes(sources[tag])
            names.append(name)
        (folder/"bench.sv").write_text(bench)
        execute(folder, "build", ["verilator", "--binary", "--timing", "-Wno-fatal",
                                  "--top-module", "bench", "-j", "2", "-MAKEFLAGS",
                                  "OBJCACHE= CFG_LDFLAGS_VERILATED=", *names, "bench.sv"], "")
        log = (folder/"build.log").read_text()
        warnings = [s for s in log.splitlines() if s.startswith(("%Warning", "%Error"))]
        if stem == "cva6-rv64":
            check_diagnostics(log)
        else:
            # Separate data_misaligned_o decoder, with a preceding default on L329.
            require(warnings == ["%Warning-CASEINCOMPLETE: cv32e40p_load_store_unit.sv:332:7: "
                                 "Case values incompletely covered (example pattern 0x2)"],
                    "unexpected LSU diagnostics")
        execute(folder, "simulation", ["obj_dir/Vbench"], "DONE")
        rows = [s for s in (folder/"simulation.log").read_text().splitlines() if s.startswith("ROW ")]
        check_rows(stem, rows)
    return dict(bench_sha256=sha256(bench.encode()).hexdigest(), warnings=sorted(warnings), rows=rows)
