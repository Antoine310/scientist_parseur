"""Read-only process receipts pinned by a separately supplied operator digest."""
from copy import deepcopy
import re

from .census_query import _load
from .completeness_observations import check


def load_process_snapshot(path, expected):
    data, actual = _load(path, 1024 * 1024)
    check(actual == expected, "process snapshot digest mismatch")
    rows = data.get("items")
    check(data.get("schema") == "local_process_receipts_v1" and isinstance(rows, list)
          and 0 < len(rows) <= 1024, "invalid process snapshot")
    records = {}
    for row in rows:
        check(isinstance(row, dict) and all(isinstance(row.get(k), str) and
              re.fullmatch("[0-9a-f]{64}", row[k]) for k in ("configuration_id", "population", "ast_sha256")),
              "invalid process identity")
        target = row.get("target")
        check(isinstance(target, str) and 0 < len(target) <= 512 and row.get("premises")
              and row.get("limitations") and row.get("writes") and row.get("processes"),
              "incomplete process provenance")
        key = row["configuration_id"], target
        check(key not in records, "ambiguous process target")
        check(row.get("status") in ("isolated_assignment_population", "refused"), "unknown writer status")
        if row["status"] == "refused":
            check(row.get("reason") and "observation" not in row, "refusal promoted")
        records[key] = row
    return actual, records


def query(snapshot, configuration_id, target):
    sha, records = snapshot
    record = records.get((configuration_id, target))
    check(record is not None, "unknown configuration or target in selected snapshot")
    return {"snapshot_sha256": sha, "record": deepcopy(record)}
