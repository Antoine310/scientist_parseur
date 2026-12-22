"""Audit exact source coordinates against independently pinned input bytes."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.decision_view import SourceView
from scripts.audit_o8_summaries import source
from scripts.check_decision_links import panel


def views(folder):
    for key, base, summaries, flow in panel(folder):
        raw = source(key)
        name = "lanes.sv" if key == "lanes" else "design.sv"
        view = SourceView(flow, key, {name: sha256(raw).hexdigest()}, {name: raw})
        for summary in summaries:
            target = summary["target"]
            response = base.overview(target)
            if response["detail_ref"]:
                yield key, view, target, response["detail_ref"]


def check(folder):
    result = {}
    for key, view, target, ref in views(folder):
        raw = source(key).decode().splitlines()
        reply = view.sources(target, ref)
        assert not reply["refused"]
        expected = [1, 3, 4]
        if key == "lanes":
            expected.extend([5, 12] if target == "lanes.b.q" else [5])
        elif target.endswith("cell_i.q"):
            expected.append(8)
        rows = reply["lines"]
        assert [r["line"] for r in rows] == expected, rows
        assert all(r["text"] == raw[r["line"]-1] for r in rows)
        assert "declaration" in rows[0]["roles"] and "process" in rows[1]["roles"]
        assert {"write", "reference"} <= set(rows[2]["roles"])
        result.setdefault(key, {})[target] = reply
    assert sum(len(v["lines"]) for p in result.values() for v in p.values()) == 28
    return result


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps(check(Path(sys.argv[1])), sort_keys=True))
