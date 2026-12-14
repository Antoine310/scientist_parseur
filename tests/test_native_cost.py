import json
import pytest

from scripts.check_rq_native_cost import pair


def test_identical_citations_and_physical_lines():
    row = dict(instance="a", slot=4, status="physical", span=[[0, 2, 3], [0, 3, 5]],
               lhs=["x"], operator="=", rhs=["a", "&", "b"])
    reply = dict(items=[row], snapshot_sha256="b"*64, files={"0": "a.sv"})
    result = pair(reply, [b"ignored", b"  x = a &", b"    b; // comment", b"ignored"])
    assert result["raw_body"] == b"  x = a &\n    b; // comment"
    assert json.loads(result["structured"]) == reply
    raw = json.loads(result["raw"])
    assert raw["items"][0].pop("lines") == result["raw_body"].decode()
    raw["items"][0].update(json.loads(result["structured_body"]))
    assert raw == reply
    row["status"] = "expanded"
    with pytest.raises(AssertionError):
        pair(reply, [])


def test_wrong_rank_archive(tmp_path):
    from scripts.check_rq_native_cost import tokenizer
    bad = tmp_path / "bad.tgz"
    bad.write_bytes(b"not an archive")
    with pytest.raises(ValueError, match="unexpected rank archive"):
        tokenizer(bad)
