from rtlprep.manifest import load_design
from rtlprep.native_adapters import build
from rtlprep.native_bindings import bindings
from rtlprep.native_census import census
from rtlprep.native_hierarchy import project


def test_empty_output(tmp_path):
    (tmp_path/"t.sv").write_text("""
module child(output logic a, b);
  assign a = 1'b0;
  assign b = 1'b1;
endmodule
module t(output logic z);
  child u(.a(z), .b());
endmodule
""")
    path = tmp_path/"design.json"
    path.write_text('{"top":"t","sources":["t.sv"]}')
    design = load_design(path)
    ref = census(design, tmp_path)
    ports = bindings(design, project(design), ref)
    sites = ref["instances"]["t.u"]["sites"]
    slot, = [i for i, site in enumerate(sites) if site[:2] == ["assignment", "actual"]]
    row = dict(instance="t.u", slot=slot, family="assignment", status="refused", reason="no_syntax")
    receipt, = build(design, tmp_path, ref, ports, dict(ref, items=[row]))["items"]
    assert receipt["port"] == "a" and receipt["status"] == "output_adapter"
