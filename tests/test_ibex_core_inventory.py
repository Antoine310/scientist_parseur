import pytest

from scripts.check_ibex_core_inventory import direct_rtl


def test_direct_ibex_fileset_excludes_tool_dependencies():
    text = """CAPI=2:
filesets:
  files_rtl:
    depend:
      - lowrisc:prim:assert
    files:
      - rtl/example_pkg.sv
      - rtl/example.sv
    file_type: systemVerilogSource
  files_lint:
    depend:
      - lowrisc:tool:check_tool_requirements
"""
    assert direct_rtl(text) == (["lowrisc:prim:assert"], ["rtl/example_pkg.sv", "rtl/example.sv"])


@pytest.mark.parametrize("line", ["      - ../example.sv", "      - rtl/a.sv: {is_include_file: true}"])
def test_direct_ibex_scope_refuses_unreviewed_source_forms(line):
    text = f"CAPI=2:\nfilesets:\n  files_rtl:\n    files:\n{line}\n    file_type: systemVerilogSource\n"
    with pytest.raises(ValueError, match="Ibex"):
        direct_rtl(text)
