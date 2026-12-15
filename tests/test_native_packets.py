from hashlib import sha256
import pytest
from rtlprep.native_packets import Packets, SCHEMA
from rtlprep.operator_lookup import encode


def test_snapshot_boundary(tmp_path):
    raw = encode(dict(schema=SCHEMA, configuration_id="c", population_sha256="p", items={}))
    path = tmp_path/"x.json"
    path.write_bytes(raw)
    with pytest.raises(ValueError):
        Packets(path, "wrong")
    view = Packets(path, sha256(raw).hexdigest())
    assert view.query("absent", 1)["status"] == "no_path_in_view"
    for slot in (True, -1, 500000):
        with pytest.raises(ValueError):
            view.query("x", slot)
