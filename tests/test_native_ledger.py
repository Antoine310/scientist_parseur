import pytest

from rtlprep.completeness_reference import digest
from rtlprep.native_ledger import ledger


def example():
    instances = {"t": {"sites": [["connection"], ["element_select"], ["process"]]}}
    identity = dict(configuration_id=digest({}), population_sha256=digest(instances))
    port = dict(instance="t", slot=0)
    return dict(
        census=dict(**identity, instances=instances, configuration={}, total=3,
                    families=dict(connection=1, element_select=1, process=1)),
        ports=dict(**identity, items=[dict(**port, refusal="type_mismatch")]),
        slices=dict(**identity, items=[dict(**port, previous="type_mismatch", refusal="type_mismatch")]),
        residual=dict(**identity, items=[dict(**port, previous="type_mismatch", status="equivalent_bits")]),
        positions=dict(**identity, items={"t": [dict(slot=1, refusal="unresolved")]}),
        domains=dict(**identity, items=[dict(instance="t", slot=1, status="conditional")]),
        packages=dict(**identity, declarations={"p::a": {"kind": "TypeAlias"}}, uses=[]),
        types=dict(**identity, types={"p::a": {}}))


def test_disjoint_ledger():
    result = ledger(**example())
    assert result["total"] == 3
    assert result["families"]["element_select"]["conditional"]["slots_sha256"] == digest([["t", 1]])
    assert result["families"]["connection"]["equivalent_bits"]["count"] == 1
    assert result["families"]["process"]["outside_two_contracts"]["count"] == 1
    assert result["package_units"]["extra_types"] == 0


@pytest.mark.parametrize("view", ["ports", "domains", "slices", "residual"])
def test_partition_changes(view):
    data = example()
    rows = data[view]["items"]
    rows *= 2
    with pytest.raises(ValueError, match="duplicate"):
        ledger(**data)
    rows.clear()
    with pytest.raises(ValueError, match="partition"):
        ledger(**data)


def test_wrong_population_and_parent():
    data = example()
    data["packages"]["configuration_id"] = "changed"
    with pytest.raises(ValueError, match="foreign"):
        ledger(**data)
    data = example()
    data["residual"]["items"][0]["previous"] = "other"
    with pytest.raises(ValueError, match="changed residual"):
        ledger(**data)
    data = example()
    data["types"]["types"].clear()
    with pytest.raises(ValueError, match="missing alias"):
        ledger(**data)
