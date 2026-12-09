import json
from pathlib import Path
import subprocess
import sys

import pytest

from rtlprep.manifest import load_design
from rtlprep.native_hierarchy import project

pytest.importorskip("pyslang")

ROOT = Path(__file__).resolve().parents[1]


def fixture(tmp_path, source, top="top"):
    (tmp_path / "circuit.sv").write_text(source)
    design = tmp_path / "design.json"
    design.write_text(json.dumps({"top": top, "sources": ["circuit.sv"]}))
    return design


def test_native_generate_and_instance_array_paths(tmp_path):
    design = fixture(tmp_path, """
module leaf(input wire [1:0] a); endmodule
module top(input wire [1:0] a);
  for (genvar n = 2; n < 4; ++n) begin : lane
    leaf grouped(a);
  end
  if (0) begin : disabled
    leaf unused(a);
  end
  leaf bus[4:3](a);
endmodule
""")
    data = project(load_design(design))
    instances = {item["path"]: item for item in data["instances"]}
    expected = {"top", "top.bus[3]", "top.bus[4]", "top.lane[2].grouped", "top.lane[3].grouped"}
    assert instances.keys() == expected
    for path in expected - {"top"}:
        row = instances[path]
        assert row["parent"] == "top" and row["module"] == "leaf"
        assert row["ports"][0]["packed_width"] == 2
        assert row["ports"][0]["direction"] == "In"
    assert project(load_design(design)) == data


def test_interface_port_metadata(tmp_path):
    design = fixture(tmp_path, """
interface wirebus;
  logic data;
  modport sink(input data);
endinterface
module client(wirebus.sink port_bus); endmodule
module top();
  wirebus wires();
  client sink(wires);
endmodule
""")
    data = project(load_design(design))
    assert [(r["path"], r["kind"]) for r in data["instances"]] == [
        ("top", "module"), ("top.sink", "module"), ("top.wires", "interface")
    ]
    port, = data["instances"][1]["ports"]
    assert port["interface"] == "wirebus" and port["modport"] == "sink"
    assert port["kind"] == "interface" and port["packed_width"] is None


def test_cli_refusal_produces_no_stale_hierarchy(tmp_path):
    design = fixture(tmp_path, "module top(); unavailable x(); endmodule\n")
    output = tmp_path / "out"
    result = subprocess.run([sys.executable, "-m", "rtlprep", "hierarchy", str(design), "--out", str(output)],
                            cwd=ROOT, capture_output=True, timeout=30)
    assert result.returncode == 2
    assert b"unavailable" in (output / "hierarchy.stderr.log").read_bytes()
    assert not (output / "rtl_hierarchy.json").exists()


def test_member_budget_refuses_instead_of_truncating(tmp_path, monkeypatch):
    design = fixture(tmp_path, "module leaf; endmodule\nmodule top; leaf a(); endmodule\n")
    monkeypatch.setattr("rtlprep.native_hierarchy.MAX_INSTANCES", 1)
    with pytest.raises(ValueError, match="instance_identity_count_budget"):
        project(load_design(design))


def test_selected_input_bindings_preserve_refusals_and_parent_identity(tmp_path):
    design = load_design(fixture(tmp_path, """module leaf(input logic a, b, output logic y); endmodule
module top(input logic a);
  wire local_name;
  leaf child(.a, .b(~a), .y(local_name));
endmodule
"""))
    targets = tuple(("top.child", port) for port in ("a", "b", "y"))
    data = project(design, input_bindings=targets)
    direct, expression, output = data["input_bindings"]
    assert direct["parent_symbol"] == "top.a"
    assert direct["use"]["line"] == 4 and direct["declaration"]["line"] == 2
    assert [row["status"] for row in (direct, expression, output)] == [
        "bound", "not_simple_name", "not_input"
    ]
    assert "parent_symbol" not in expression and "parent_symbol" not in output
    assert "input_bindings" not in project(design)
    with pytest.raises(ValueError, match="Unresolved input bindings"):
        project(design, input_bindings=(("top.child", "absent"),))
