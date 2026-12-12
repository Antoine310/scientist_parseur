import pytest

from rtlprep.completeness_hierarchy import xml_instances


def test_xml_hierarchy_decodes_generate_indices_and_original_module(tmp_path):
    path = tmp_path / "input.xml"
    path.write_text('''<verilator_xml>
      <files><file id="f" filename="test.sv"/></files>
      <cells><cell hier="top" submodname="top" loc="f,1,1,1,4">
        <cell hier="top.g__BRA__3__KET__.u" submodname="leaf__W2" loc="f,9,1,9,2"/>
      </cell></cells>
      <netlist><module name="top" origName="top"/><module name="leaf__W2" origName="leaf"/></netlist>
    </verilator_xml>''')
    assert xml_instances(path)["top.g[3].u"] == {
        "module": "leaf", "parent": "top", "file": "test.sv", "line": 9,
    }
    path.write_text(path.read_text().replace("top.g__BRA__", "other.g__BRA__"))
    with pytest.raises(ValueError, match="ambiguous Verilator cell hierarchy"):
        xml_instances(path)
