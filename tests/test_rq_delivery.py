import json
from hashlib import sha256

import pytest

from rtlprep.completeness_reference import digest
from rtlprep.mcp_data import ReadOnlyRtl
from rtlprep.rq_delivery import SCHEMA, labels, load_delivery, sites


def fixture():
    h = "a"*64
    path = "/design/members/1"
    key = digest([h, path, "case"])
    arm = digest([key, 0])
    source = dict(file="d.sv", line=3, column=1)
    item = dict(ast_path=path, family="case", view_status="mismatch", source=source,
                line_sha256=h, refusal="no_local_contract", fact=None, arms=[arm])
    return dict(schema=SCHEMA, configuration=h, ast=h, graph=h, population=h, top="d",
                files={"d.sv": h}, denominator=digest([key]), items={key: item},
                links={"/guard": dict(assignment=h, arm=arm)},
                arms={arm: dict(case_id=key, arm=0, ast_path=path+"/items/0/expressions",
                                labels=[dict(value=i) for i in range(17)], source=source, line=4)})


def save(tmp_path, data):
    path = tmp_path / "snapshot.json"
    path.write_text(json.dumps(data))
    return path, sha256(path.read_bytes()).hexdigest()


def test_read_only_pages_and_exact_filters(tmp_path):
    pair = save(tmp_path, fixture())
    snapshot = ReadOnlyRtl(rq_snapshot=pair).rq_snapshot
    row, = sites(snapshot, file="d.sv", line=3)["items"]
    assert row["refusal"] == "no_local_contract"
    row["source"]["line"] = 0
    assert sites(snapshot, site_id=row["id"])["items"][0]["source"]["line"] == 3
    assert labels(snapshot, guard="/guard", offset=16)["items"] == [dict(value=16)]
    assert labels(snapshot, arm_id=row["arms"][0])["total"] == 17
    for args in [dict(line=0), dict(file="other"), dict(limit=True), dict(limit=33), dict(offset=1)]:
        with pytest.raises(ValueError):
            sites(snapshot, **args)
    with pytest.raises(ValueError):
        labels(snapshot, guard="/guard", arm_id=row["arms"][0])
    with pytest.raises(ValueError):
        ReadOnlyRtl(rq_snapshot=pair, graph_file=tmp_path / "other.json")


def test_digest_and_identity_rejections(tmp_path):
    data = fixture()
    path, _ = save(tmp_path, data)
    with pytest.raises(ValueError, match="digest"):
        load_delivery(path, "0"*64)
    data["configuration"] = "b"*64
    with pytest.raises(ValueError, match="occurrence"):
        load_delivery(*save(tmp_path, data))
    data = fixture()
    data["links"]["/guard"]["arm"] = "foreign"
    with pytest.raises(ValueError, match="foreign"):
        load_delivery(*save(tmp_path, data))
