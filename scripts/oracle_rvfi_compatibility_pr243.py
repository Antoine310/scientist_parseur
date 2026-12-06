"""Reconcile the pinned upstream wrapper's bindings with Verilator diagnostics."""
import re


def inventory(interface, wrapper):
    source = re.sub(r"//[^\n]*", "", interface)
    header, = re.findall(r"(?ms)^module cv32e40p_rvfi\b.*?^\)\s*\(\s*(.*?)^\);", source)
    ports = {}
    for raw in header.split(","):
        decl = re.sub(r"\[[^]]+\]", "", raw).split()
        assert len(decl) == 3 and decl[0] in ("input", "output") and decl[2] not in ports
        ports[decl[2]] = decl[0]
    body, = re.findall(r"(?s)\)\s*rvfi_i\s*\((.*?)\n\s*\);", re.sub(r"//[^\n]*", "", wrapper))
    bindings = re.findall(r"\.(\w+)\s*\(", body)
    assert len(bindings) == len(set(bindings)) and set(bindings) <= ports.keys()
    return {"input_count": sum(v == "input" for v in ports.values()),
            "output_count": sum(v == "output" for v in ports.values()), "bindings": sorted(bindings),
            "unbound_inputs": sorted(p for p in set(ports) - set(bindings) if ports[p] == "input"),
            "unbound_outputs": sorted(p for p in set(ports) - set(bindings) if ports[p] == "output")}


def lint_warnings(log, evidence):
    warnings = re.findall(r"(?m)^%Warning-PINMISSING: .*cv32e40p_tb_wrapper\.sv:\d+:\d+: Instance has missing pin: '(\w+)'", log)
    assert sorted(warnings) == sorted(evidence["unbound_inputs"] + evidence["unbound_outputs"])
    return len(warnings)


def build_status(log, returncode):
    if returncode == 0:
        return "compiled"
    diagnostic = r"(?m)^V\w+_cv32e40p_rvfi\w*\.cpp:\d+:\d+: error: .*__Vfork_\d+__sync.*was not declared in this scope.*"
    diagnostics = [line for line in log.splitlines() if ".cpp:" in line and "error:" in line]
    assert diagnostics and all(re.fullmatch(diagnostic, line) for line in diagnostics)
    assert returncode == 1 and re.search(r"(?m)^%Error: make .* exited with 2", log)
    return "generated_cpp_fork_sync_error"
