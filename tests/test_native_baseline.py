import pytest

from rtlprep.completeness_reference import digest
from rtlprep.native_baseline import baseline, percent


def example():
    families = ["conversion", "connection", "element_select", "range_select", "parameter", "process"]
    blocks = {"t": {"sites": [[f, "body", None] for f in families]}}
    ids = dict(configuration_id=digest({}), population_sha256=digest(blocks))
    census = dict(**ids, instances=blocks, configuration={}, families=dict.fromkeys(families, 1), total=6)
    ledger = dict(**ids, total=6, families={
        f: {("outside_two_contracts" if i >= 4 else "fixed"): dict(count=1, slots_sha256=digest([["t", i]]))}
        for i, f in enumerate(families)})
    processes = dict(**ids, items={"t": [dict(slot=5, status="other_process_syntax")]})
    fidelity = dict(**ids, inputs=dict(ledger=digest(ledger), processes=digest(processes)),
                    families={"process": {"other_process_syntax": 1}}, other_families={"parameter": 1})
    return dict(census=census, ledger=ledger, processes=processes, fidelity=fidelity,
                identifiers=dict(**ids, items={"t": [dict(slot=4, status="matched")]}),
                constructs=dict(**ids, items={}, links={}),
                macro=dict(**ids, items={"t": [dict(slot=5, status="matched", previous="other_process_syntax")]}))


def test_family_denominators():
    assert percent(1, 32) == "3.13"
    with pytest.raises(ValueError):
        percent(0, 0)
    data = example()
    result = baseline(**data)
    assert result["families"]["process"]["statuses"] == {"assertion_span": dict(count=1, percent="100.00")}
    data["macro"]["items"]["t"][0]["previous"] = "bad"
    with pytest.raises(ValueError, match="predecessor"):
        baseline(**data)


def test_no_double_counting():
    data = example()
    data["identifiers"]["items"]["t"] *= 2
    with pytest.raises(ValueError, match="duplicate"):
        baseline(**data)
    data = example()
    data["fidelity"]["other_families"]["parameter"] = 2
    with pytest.raises(ValueError, match="denominator"):
        baseline(**data)
    data = example()
    data["ledger"]["total"] = 0
    with pytest.raises(ValueError, match="fidelity input"):
        baseline(**data)
