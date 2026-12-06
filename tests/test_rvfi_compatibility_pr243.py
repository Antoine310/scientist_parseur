import pytest

from scripts.oracle_rvfi_compatibility_pr243 import build_status, inventory, lint_warnings


def test_inventory_distinguishes_unconnected_inputs_from_outputs():
    interface = "module cv32e40p_rvfi #(parameter FPU=0)\n)(\ninput logic clk, input logic inhibit, output logic valid\n);"
    wrapper = "cv32e40p_rvfi #(0) rvfi_i (\n.clk(clk)\n);"
    ports = inventory(interface, wrapper)
    assert ports["unbound_inputs"] == ["inhibit"] and ports["unbound_outputs"] == ["valid"]
    log = "\n".join(f"%Warning-PINMISSING: bhv/cv32e40p_tb_wrapper.sv:1:1: Instance has missing pin: '{name}'"
                    for name in ("inhibit", "valid"))
    assert lint_warnings(log, ports) == 2
    with pytest.raises(AssertionError):
        lint_warnings(log.splitlines()[1], ports)


def test_nonmatching_compiler_failure_remains_a_failure():
    log = "Vtop_cv32e40p_rvfi__0.cpp:1:2: error: '__Vfork_2__sync' was not declared in this scope\n%Error: make model exited with 2"
    assert build_status(log, 1) == "generated_cpp_fork_sync_error"
    with pytest.raises(AssertionError):
        build_status(log + "\nVother.cpp:1:2: error: unrelated", 1)
