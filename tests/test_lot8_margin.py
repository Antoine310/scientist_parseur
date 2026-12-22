"""Public controls for the retrospective bound. No private cases or inference."""
from itertools import product
import shutil

import pytest

from rtlprep.operator_lookup import encode
from scripts.lot8_example import messages, sources
from scripts.lot8_example_check import expected, grant_expression
from scripts.lot8_margin import (
    bounds, breakeven, h12, h17, inputs, lot7, partition, report, sensitivity,
)


def test_hindsight_cannot_add_independent_minima():
    rows = [dict(x=12, y=8), dict(x=1, y=5), dict(x=4, y=4)]
    result = bounds(rows, ("x", "y"))
    # Enumerate every assignment independently on a small invented panel.
    costs = [sum(row[a] for row, a in zip(rows, choices))
             for choices in product("xy", repeat=3)]
    assert result["ideal"] == min(costs) == 13
    assert result["fixed"] == 17 and result["margin"] == 4
    assert result["unique_min"] == {"x": 1, "y": 1} and result["ties"] == 1
    assert partition(dict(g1=rows[:1], g2=rows[1:]), "xy")["group_floor"] == 13
    assert partition(dict(g1=rows), "xy")["group_floor"] == 17
    assert bounds([dict(x=0, y=0)], "xy")["ties"] == 1


@pytest.mark.parametrize("row", [dict(x=1), dict(x=0, y=-1), dict(x=False, y=2),
                                 dict(x=1., y=2), dict(x=4, y=None), dict(x=0, y=1, z=2)])
def test_bad_row_cannot_improve_the_bound(row):
    with pytest.raises(ValueError):
        bounds([dict(x=5, y=10), row], ("x", "y"))


def test_recompute_fixed_baseline_after_group_withdrawal():
    families = [[dict(a=3, b=1)]*6 for _ in range(6)] + [[dict(a=1, b=3)]*6 for _ in range(6)]
    assert sensitivity(families, "ab") == dict(omissions=12, minimum="10/21", maximum="10/21")
    families[2] = families[2][:-1]
    with pytest.raises(ValueError, match="family"):
        sensitivity(families, "ab")


def test_cost_offset_rounds_up_at_integer_prices():
    result = breakeven(dict(raw=100, index=105, edges=112), [1, 4])
    assert result["raw_to_index"]["output_to_offset"] == {"1": 5, "4": 2}
    assert result["raw_to_edges"]["output_to_offset"]["4"] == 3
    with pytest.raises(ValueError):
        breakeven({}, [False])


def test_public_result_preserves_unobserved_and_failed_cases():
    data = report()
    assert data["lot7"] is None and data["selector"] == "deferred" and data["o8j"] == "missing"
    assert data["spend_nusd"] == data["api_calls"] == 0
    totals = data["h12"]["totals"]
    assert totals["C"]["exact"] == 3 and sum(r["cost_nusd"] for r in totals.values()) == 627946000
    assert totals["D"]["total_tokens"] == 38480
    measures = data["h12"]["equal_score"]
    assert measures["output_tokens"]["margin"] == 155
    assert measures["cost_nusd"]["margin"] == measures["total_tokens"]["margin"] == 0
    assert data["h17"]["union"]["over_cap"] == dict(raw=12, table=0)
    assert not data["h17"]["union"]["all_pairs_fit"]
    assert data["h17"]["union"]["input_tokens"]["all"]["n"] == 12


def test_h17_reconcile_deltas_and_original_strata():
    _, sources_ = inputs()
    for scope, panel in report()["h17"].items():
        rows = [r for r in sources_["h17/plan.json"]["rows"] if r["scope"] == scope]
        for metric, left, right in [("input_tokens", "raw", "table"),
                                    ("unnumbered_bodies", "plain_body", "table_body")]:
            result = panel[metric]
            assert result["by_group"]["csr"]["n"] == 4
            assert result["by_group"]["non_csr"]["n"] == 8
            differences = [r[left]-r[right] for r in rows]
            assert result["all"]["margin"] == min(sum(max(0, d) for d in differences),
                                                  sum(max(0, -d) for d in differences))


@pytest.mark.parametrize("fault", ["absent", "duplicate", "double_charge", "invalid", "score", "bool"])
def test_h12_broken_pair_or_accounting(fault):
    plan, old = inputs()
    data = old["h12/results.json"]
    if fault == "absent":
        data.pop()
    elif fault == "duplicate":
        data[-1] = data[0]
    elif fault == "double_charge":
        data[0]["cost_nusd"] += 5000*data[0]["reasoning_tokens"]
    elif fault == "invalid":
        data[0]["valid"] = False
    elif fault == "score":
        data[0].update(citations=False, exact=False)
    else:
        data[0]["reasoning_tokens"] = False
    with pytest.raises(ValueError, match="H12"):
        h12(data, plan["panels"]["h12"])


@pytest.mark.parametrize("fault", ["scope", "identity", "files"])
def test_h17_rejects_misaligned_questions(fault):
    plan, old = inputs()
    data = old["h17/plan.json"]
    row = data["rows"][1]
    if fault == "scope":
        row["scope"] = "original"
    elif fault == "identity":
        row["net"] = "unrelated"
    else:
        row["files"] = []
    with pytest.raises(ValueError, match="H17"):
        h17(data, plan["panels"]["h17"])


def test_bad_dry_receipt_is_rejected_before_private_reads(tmp_path):
    plan, _ = inputs()
    record = tmp_path/"dry.json"
    record.write_bytes(encode({"setup_ns": 10, "strict_success": 1}))
    with pytest.raises(ValueError, match="dry run drift"):
        lot7(plan, tmp_path, tmp_path, tmp_path, record)


def test_binary_truth_table_and_directed_sequence():
    a, b = expected(False), expected(True)
    assert len(a) == len(b) == 9 + 2*32768
    assert a[:9] == [0, 3, 3, 5, 5, 7, 7, 7, 9]
    assert b[:9] == [0, 0, 5, 5, 5, 5, 9, 9, 9]
    for normal, reverse in zip(a[10::4], b[10::4], strict=True):
        assert 0 <= normal < 64 and 0 <= reverse < 64
    assert a[12::4] == b[12::4] == [0]*16384
    assert sum(x != y for x, y in zip(a[10::4], b[10::4], strict=True)) == 8064


@pytest.mark.skipif(shutil.which("slang") is None, reason="slang unavailable")
def test_complete_views_preserve_the_operator_text_while_projected_edges_collide(tmp_path):
    base = messages(tmp_path)
    flip = messages(tmp_path, reverse_stall=True)
    for k in ("raw", "index", "edges"):
        assert base[k]["rtl"] == base["raw"]["rtl"] and base[k] != flip[k]
        for name, numbered in base[k]["rtl"].items():
            assert numbered == [[n, s] for n, s in enumerate(sources(False)[name].splitlines(), 1)]
    assert base["index"]["index"] == flip["index"]["index"] == base["edges"]["index"]
    graph = base["edges"]["graph"]
    assert graph == flip["edges"]["graph"] and "expressions" not in graph
    assert len(graph["edges"]) == 14 and len(base["index"]["index"]["signals"]) == 13
    assert any(e["source"] == "system_top.accept" and e["target"] == "system_top.u_dst.load"
               and e["kind"] == "port_input" and e["location"] == {"file": "system.sv", "line": 5}
               for e in graph["edges"])
    left = grant_expression(tmp_path, False)
    right = grant_expression(tmp_path, True)
    assert left["right"]["operator"] == "LogicalNot" and left["right"]["operand"] == right["right"]
