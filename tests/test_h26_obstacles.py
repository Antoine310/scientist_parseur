from copy import deepcopy

import pytest

from scripts.h20_check import isolated
from scripts.h26_obstacles import check, instrument
from scripts.h26_reference import EXPECTED, INDEX, TERNARY


def test_precommitted_counts():
    assert sum(r[-1] for r in EXPECTED.values() if r[2] == "?") == 71
    assert sum(r[-1] for r in EXPECTED.values() if r[2] != "?") == 66
    assert len(EXPECTED) == 20


@pytest.mark.parametrize("change", ["absent", "extra", "coordinate", "kind", "value", "arm", "token"])
def test_reference_does_not_accept_global_counts_only(change):
    truth = {("i", 1): [INDEX, [0, 3, 5], "0", "literal"],
             ("j", 1): [TERNARY, [0, 6, 8], "?", "signal"]}
    records = {key: dict(identity=deepcopy(row)) for key, row in truth.items()}
    a, b = records.values()
    a.update(value=0, domain=[3, 0])
    b.update(arms=[2, 2], result_bits=2)
    assert check(records, truth)["observations"] == 2
    if change == "absent":
        records.pop(("j", 1))
    elif change == "extra":
        records["k", 2] = a
    elif change == "coordinate":
        a["identity"][1][1] += 1
    elif change == "kind":
        a["identity"][3] = "signal"
    elif change == "token":
        a["identity"][2] = "1"
    elif change == "value":
        a["value"] = -1
    else:
        b["arms"][0] += 1
    with pytest.raises(ValueError):
        check(records, truth)


@pytest.mark.parametrize("rhs,expected", [
    ("a[0]", [INDEX, "0", "literal"]),
    ("a[M]", [INDEX, "M", "parameter"]),
    ("a[j]", [INDEX, "j", "signal"]),
    ("b ? a[0] : a[1]", [TERNARY, "?", "signal"]),
    ("M ? b : c", [TERNARY, "?", "parameter"]),
])
def test_probe_finds_first_obstacle_without_changing_decision(tmp_path, rhs, expected):
    pytest.importorskip("pyslang")
    src = ("module top #(parameter int M=1)(input logic [1:0] a,j, input logic b,c,output logic y);"
           f"always_comb y={rhs}; endmodule")
    seen = {}
    result = isolated(tmp_path, src, "top", "top.sv", compiler=instrument(seen))
    item, = result["items"]
    obs, = seen.values()
    reason, _, token, kind = obs["identity"]
    assert item["reason"] == reason
    assert [reason, token, kind] == expected
