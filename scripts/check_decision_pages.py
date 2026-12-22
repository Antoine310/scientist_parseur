"""Reconstruct complete evidence from pages, including every execution order."""
import json
from pathlib import Path
import sys

from rtlprep.decision_view import read
from rtlprep.operator_lookup import encode
from scripts.check_decision_sources import views


def dialogue(view, target):
    ref = None
    for stage, limit in [("summary", 4096), ("detail", 4096), ("rtl", 640)]:
        query = dict(target=target, stage=stage, max_bytes=limit)
        if ref:
            query["ref"] = ref
        rows = []
        while True:
            reply = read(view, **query)
            assert len(encode(reply)) <= limit
            assert reply["offset"] == len(rows) and reply["rows"], reply["stop"]
            rows.extend(reply["rows"])
            yield query, reply
            if reply["stop"] == "end":
                assert reply["cursor"] is None
                break
            query = dict(query, cursor=reply["cursor"])
        if stage == "summary":
            assert rows == [view.overview(target)]
            ref = rows[0]["detail_ref"]
        elif stage == "detail":
            items = []
            for row in rows[1:]:
                if "item" in row:
                    assert row["index"] == len(items)
                    items.append(dict(row["item"], paths=[]))
                else:
                    items[row["index"]]["paths"].append(row["path"])
            assert dict(rows[0], items=items) == view.detail(target, ref)
        else:
            assert dict(rows[0], lines=[r["line"] for r in rows[1:]], refused=[]) == view.sources(target, ref)


def check(folder):
    result = {}
    for key, view, target, ref in views(folder):
        turns = list(dialogue(view, target))
        for stage in ("detail", "rtl"):
            full = read(view, target, stage, ref, 1048576)
            size = len(encode(full))
            assert read(view, target, stage, ref, size) == full
            assert read(view, target, stage, ref, size-1)["stop"] != "end"
        result.setdefault(key, {})[target] = turns
    return result


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps(check(Path(sys.argv[1])), sort_keys=True))
