"""Check the pinned core's error wiring and replay diagnostic-port witnesses."""
import re


def core_boundary(core):
    text = re.sub(r"//[^\n]*", "", core)
    params = dict(re.findall(r"\blocalparam\s+(PULP_SECURE|USE_PMP)\s*=\s*(\d+)\s*;", text))
    assert params == {"PULP_SECURE": "0", "USE_PMP": "0"}
    assert re.search(r"if\s*\(PULP_SECURE\s*&&\s*USE_PMP\)\s*begin\s*:\s*gen_pmp\b", text)
    block, = re.findall(r"(?s)end\s+else\s+begin\s*:\s*gen_no_pmp\b(.*?)\bend\b", text)
    assert re.findall(r"assign\s+data_err_pmp\s*=\s*([^;]+);", block) == ["1'b0"]
    lsu, = re.findall(r"(?s)cv32e40p_load_store_unit\s*#\(.*?\)\s*load_store_unit_i\s*\((.*?)\n\s*\);", text)
    assert re.findall(r"\.data_err_i\s*\(\s*([^()\s]+)\s*\)", lsu) == ["1'b0"]
    assert re.findall(r"\.data_err_pmp_i\s*\(\s*([^()\s]+)\s*\)", lsu) == ["data_err_pmp"]
    return {"pulp_secure": 0, "use_pmp": 0, "generate_scope": "gen_no_pmp", "lsu_external_error": 0, "lsu_pmp_error": 0}


def expected(control, *, mutant=False):
    grant, valid, write, error, pmp = [(control >> bit) & 1 for bit in range(5)]
    diagnostic = 1 << write if grant and pmp else 0
    response_error = error and (valid or not mutant)
    return (int(response_error) << 3) | (valid << 2) | diagnostic


def witness(log):
    assert "SAT proof finished - model found: FAIL!" in log
    pairs = re.findall(r"(?m)^\s*\\(control|observed)\s+[-\d]+\s+[0-9a-f]+\s+([01]+)\s*$", log)
    data = {key: int(bits, 2) for key, bits in pairs}
    assert len(pairs) == 2 and data.keys() == {"control", "observed"}
    control = data["control"]
    assert data["observed"] == expected(control) != expected(control, mutant=True)
    assert control & 8 and not (control & 2)
    return {**data, "mutant": expected(control, mutant=True)}
