"""Read-only, operator-pinned NBA site records. The digest is not a semantic proof."""
from copy import deepcopy
import re

from .census_query import _load
from .completeness_observations import check


def load_coordinates(path, expected):
    data, actual = _load(path, 2 * 1024 * 1024)
    check(actual == expected, "coordinate digest mismatch")
    rows = data.get("items")
    check(data.get("schema") == "nba_coordinates_v1" and isinstance(rows, list)
          and 0 < len(rows) <= 1024, "invalid coordinate snapshot")
    seen = set()
    for row in rows:
        check(isinstance(row, dict) and all(isinstance(row.get(k), str) and
              re.fullmatch("[0-9a-f]{64}", row[k]) for k in ("configuration_id", "population", "ast_sha256", "id")),
              "invalid coordinate identity")
        key = row["configuration_id"], row["id"]
        check(key not in seen, "duplicate coordinate")
        seen.add(key)
        check(row.get("source") and row.get("ast_path") and row.get("premises") and row.get("limitations")
              and row.get("kind") == "conditional_nba_destination", "missing provenance")
        check((row.get("status") == "unknown" and row.get("reason") and "bits" not in row) or
              (row.get("status") == "located" and row.get("bits") and row.get("target") and "reason" not in row),
              "invalid baseline location")
    for row in rows:
        for pair in row.get("pairs", []):
            check(isinstance(pair, dict) and row["id"] in pair.get("sites", [])
                  and all((row["configuration_id"], k) in seen for k in pair["sites"]), "unbound pair")
    return actual, rows


def query(snapshot, configuration_id=None, site_id=None, offset=0, limit=8):
    digest, rows = snapshot
    check(type(offset) is int and offset >= 0 and type(limit) is int and 1 <= limit <= 16, "invalid page")
    selected = [r for r in rows if (configuration_id is None or r["configuration_id"] == configuration_id)
                and (site_id is None or r["id"] == site_id)]
    check(selected and offset < len(selected), "unknown coordinate selection")
    return dict(snapshot_sha256=digest, total=len(selected), offset=offset,
                items=deepcopy(selected[offset:offset+limit]))
