from hashlib import sha256
import pytest
from scripts.check_rq_native_search import classify, index_sources


def test_candidates(tmp_path):
    raw = b'logic data, data2; // data\na. /* comment */ data = data;\n'
    path = tmp_path/"x.sv"
    path.write_bytes(raw)
    config = dict(files=[path.name], checksums={path.name: sha256(raw).hexdigest()})
    lines, (all_names, filtered), diagnostics = index_sources(tmp_path, config)
    assert not diagnostics and lines[0][0].endswith("// data")
    assert len(all_names["data"]) == 3 and len(filtered["data"]) == 2
    assert classify(filtered["data"], (0, 1, 7)) == "ambiguous"
    assert classify(filtered["data2"], (0, 1, 13)) == "unique"
    assert classify(filtered["data"], all_names["data"][1]) == "miss"
    assert classify([], (0, 1, 7)) == "miss"
    path.write_bytes(raw+b" ")
    with pytest.raises(ValueError):
        index_sources(tmp_path, config)
