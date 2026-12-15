import pytest

from rtlprep.completeness_reference import digest
from rtlprep.operator_lookup import OperatorLookup


def example():
    conf = {"files": {"a.sv": "hash"}}
    instances = {"t": {"sites": [["binary_operator"]] * 4}}
    ids = dict(configuration_id=digest(conf), population_sha256=digest(instances))
    ref = dict(**ids, configuration=conf, files=["a.sv"], instances=instances)
    rows = [dict(slot=i, operation=op, token=token, status="matched", location=[0, 3, col])
            for i, (op, token, col) in enumerate([("Add", "+", 4), ("Add", "+", 4), ("Subtract", "-", 8)])]
    rows.append(dict(slot=3, operation="Add", status="non_file_token"))
    return ref, dict(**ids, items={"t": rows})


def test_lookup_abstention_and_consensus():
    ref, data = example()
    idx = OperatorLookup(ref, data, digest(data))
    result = idx.query("t", file="a.sv", line=3)
    assert result["status"] == "ambiguous" and "operation" not in result
    common = idx.query("t", file="a.sv", line=3, column=4)
    assert common["operation"] == "Add" and common["count"] == 2 and "slot" not in common
    assert idx.query("t", file="a.sv", line=3, column=8) == idx.query("t", slot=2)
    assert idx.query("other", slot=0)["status"] == "no_candidate"
    assert idx.query("t", slot=3)["status"] == "unqualified"
    with pytest.raises(ValueError, match="invalid slot"):
        idx.query("t", slot=2, line=4)
    with pytest.raises(ValueError, match="budget"):
        idx.query("t"*3000, slot=2)


def test_lookup_integrity():
    ref, data = example()
    checksum = digest(data)
    data["items"]["t"].pop()
    with pytest.raises(ValueError, match="changed operator"):
        OperatorLookup(ref, data, checksum)
    with pytest.raises(ValueError, match="partition"):
        OperatorLookup(ref, data, digest(data))
    ref["instances"].clear()
    with pytest.raises(ValueError, match="foreign"):
        OperatorLookup(ref, data, digest(data))
