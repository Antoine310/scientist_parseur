import json
from unittest.mock import Mock

import pytest

from scripts import rq3_retry as retry
from scripts.rq3_standard import post, GENERATE


@pytest.fixture
def history():
    common = dict(actor={"login": "Antoine310"}, event="workflow_dispatch",
                  head_branch="main", run_attempt=1)
    original = dict(common, id=retry.ORIGINAL, head_sha=retry.HEAD, conclusion="failure",
                    display_title=retry.PREFIX+retry.MODE)
    current = dict(common, id=retry.ORIGINAL+1, head_sha="new", status="in_progress",
                   display_title=retry.RETRY+retry.MODE)
    archive = dict(id=17033267085, workflow_run={"id": retry.ORIGINAL},
                   expired=False, digest=retry.DIGEST)
    return [current, original, {"display_title": retry.PREFIX+"check"}], archive


def test_single_retry(history):
    runs, archive = history
    rid = retry.ORIGINAL+1
    assert retry.verify(runs, archive, rid, "new") == rid
    for bad in (runs[:1], runs + [runs[0]], runs + [dict(runs[0], id=rid+1)]):
        with pytest.raises(ValueError):
            retry.verify(bad, archive, rid, "new")
    with pytest.raises(ValueError):
        retry.verify(runs, dict(archive, digest="changed"), rid, "new")


@pytest.mark.parametrize("index,change", [
    (0, {"run_attempt": 2}), (0, {"actor": {"login": "another"}}),
    (0, {"head_branch": "feature"}), (0, {"head_sha": "other"}),
    (1, {"conclusion": "success"}), (1, {"head_sha": "other"}),
    (1, {"display_title": "unknown"}),
])
def test_reject_drift(history, index, change):
    runs, archive = history
    runs[index].update(change)
    with pytest.raises(ValueError):
        retry.verify(runs, archive, retry.ORIGINAL+1, "new")


@pytest.mark.parametrize("code", ["insufficient_quota", "rate_limit_exceeded", "private"])
def test_error_code_allowlist(code):
    connection = Mock()
    response = connection.getresponse.return_value
    response.status = 429
    response.read.return_value = json.dumps({"error": {"code": code, "message": "private"}}).encode()
    with pytest.raises(ValueError, match="HTTP 429") as error:
        post(connection, GENERATE, b"{}", {})
    assert "private" not in str(error.value)
    assert (code in str(error.value)) == (code != "private")
    connection.request.assert_called_once()
