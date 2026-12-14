from hashlib import sha256
import pytest

from rtlprep.completeness_reference import digest
from rtlprep.raw_anchors import crosswalk


def test_raw_multiplicity(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_bytes(b"// abc\r\nx + y\n")
    config = {"files": {src.name: sha256(src.read_bytes()).hexdigest()}}
    block = {"sites": [["op", "body", x] for x in ([0, 2, 1], [0, 2, 1], [0, 2, 2], None)]}
    data = {"top": block, "other": {"sites": [["op", "body", [0, 2, 1]]]}}
    ref = dict(configuration=config, configuration_id=digest(config), files=[src.name],
               population_sha256=digest(data), instances=data, families={"op": 5})
    result = crosswalk(tmp_path, ref)
    assert result["totals"] == dict(tokens=3, shared=1, pointed=1, diagnostics=0)
    assert result["families"]["op"] == dict(collision=2, unique_in_instance_family=1,
                                            unanchored=1, not_token_start=1)
    src.write_text("x - y")
    with pytest.raises(ValueError, match="changed raw source"):
        crosswalk(tmp_path, ref)
