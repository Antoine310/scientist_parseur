import json

import pytest

from rtlprep.census_query import file_sha
from rtlprep.process_snapshot import load_process_snapshot, query


def test_pinned_process_snapshot_and_exact_target(tmp_path):
    path = tmp_path / "processes.json"
    record = {"configuration_id": "a"*64, "population": "b"*64, "ast_sha256": "c"*64,
              "target": "one.x", "status": "refused", "reason": "non_scalar_logic",
              "writes": ["w"], "processes": ["p"], "premises": ["binary"], "limitations": ["local"]}
    data = {"schema": "local_process_receipts_v1", "items": [record]}
    path.write_text(json.dumps(data))
    sha = file_sha(path)
    snapshot = load_process_snapshot(path, sha)
    query(snapshot, "a"*64, "one.x")["record"].clear()
    assert query(snapshot, "a"*64, "one.x")["record"] == record
    with pytest.raises(ValueError, match="unknown"):
        query(snapshot, "a"*64, "other.x")
    record["observation"] = {"samples": 1}
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="digest mismatch"):
        load_process_snapshot(path, sha)
    with pytest.raises(ValueError, match="refusal promoted"):
        load_process_snapshot(path, file_sha(path))
    del record["observation"]
    data["items"].append(record)
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="ambiguous"):
        load_process_snapshot(path, file_sha(path))
