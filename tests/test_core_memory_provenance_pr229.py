import pytest

from scripts.oracle_core_memory_provenance_pr229 import Sample, provenance


def test_response_with_same_edge_store_grant_keeps_older_load_identity():
    load, store = 0x0003A183, 0x0013A423
    rows = [Sample(15, 0x110, 1, 0, 0, 0, 0, 1, 1, 0, 1, 1, 6, 0x40, 15, 0, 0),
            Sample(16, 0x118, 1, 1, 0, 0, 0, 1, 1, 1, 1, 1, 7, 0x48, 15, 77, 19),
            Sample(17, 0x118, 0, 1, 0, 0, 0, 0, 1, 1, 0, 1, 3, 0x48, 15, 0, 19)]
    issued = [(14, 0x110, load), (15, 0x118, store)]
    records = provenance(rows, issued)
    assert [(r["pc"], r["word"], r["grant_cycle"], r["response_cycle"], r["value"]) for r in records] == [
        (0x110, load, 15, 16, 19), (0x118, store, 16, 17, 77),
    ]
    with pytest.raises(AssertionError):
        provenance([rows[0], rows[1]._replace(pc=0x110), rows[2]], issued)
    with pytest.raises(AssertionError):
        provenance([rows[0], rows[1]._replace(outstanding=0), rows[2]], issued)
