import hashlib
import pytest

from rtlprep.native_delivery import Delivery, SCHEMA
from rtlprep.operator_lookup import encode


def test_native_query_isolation(tmp_path):
    path = tmp_path / "view.json"
    item = dict(instance="top", slot=3, status="field", family="member_access",
                name="field", use=[0, 5, 1], declaration=[0, 1, 3])
    data = dict(schema=SCHEMA, configuration_id="a"*64, population_sha256="b"*64,
                files=["t.sv"], checksums={"t.sv": "c"*64}, items=[item])
    raw = encode(data)
    path.write_bytes(raw)
    sha = hashlib.sha256(raw).hexdigest()
    view = Delivery(path, sha)
    assert view.query("member_access", "top", 3)["items"] == [item]
    assert view.query("assignment", "top", 3)["items"] == []
    assert view.query("member_access", offset=1)["total"] == 1
    assert view.query("member_access")["files"] == {"0": "t.sv"}
    for query in (dict(limit=65), dict(instance="top"), dict(slot=3), dict(offset=-1)):
        with pytest.raises(ValueError):
            view.query("member_access", **query)
    path.write_bytes(raw+b" ")
    with pytest.raises(ValueError, match="untrusted"):
        Delivery(path, sha)
    data["items"].append(item)
    path.write_bytes(encode(data))
    with pytest.raises(ValueError, match="duplicate"):
        Delivery(path, hashlib.sha256(path.read_bytes()).hexdigest())
