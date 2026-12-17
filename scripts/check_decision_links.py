"""Compare progressive responses with the frozen C2 and C3 reports."""
import json
from pathlib import Path
import sys

from rtlprep.decision_view import DecisionView
from rtlprep.operator_lookup import encode


def panel(folder):
    flows = json.loads((folder/"decisions.json").read_bytes())
    summaries = json.loads((folder/"summaries.json").read_bytes())
    assert flows.keys() == summaries.keys() == {"off", "on", "lanes"}
    for key, raw in sorted(flows.items()):
        assert raw["rtl_sha256"] == summaries[key]["rtl_sha256"]
        filename = "lanes.sv" if key == "lanes" else "design.sv"
        view = DecisionView(raw["flow"], key, {filename: raw["rtl_sha256"]})
        yield key, view, summaries[key]["summaries"], raw["flow"]


def check(folder):
    result = {}
    for key, view, summaries, flow in panel(folder):
        rows = []
        for summary in summaries:
            target = summary["target"]
            response = view.overview(target)
            assert encode(response["summary"]) == encode(summary)
            if target.endswith(".ghost"):
                assert response["detail_ref"] is None and summary["status"] == "not_in_view"
                continue
            assert summary["status"] == "local_paths"
            detail = view.detail(target, response["detail_ref"])
            assert detail["snapshot"] == response["snapshot"]
            item, = detail["items"]
            assert item["process"] == summary["process"]
            rows.append(item)
        assert encode(sorted(rows, key=lambda i: i["target"])) == encode(
            sorted(flow["items"], key=lambda i: i["target"]))
        counts = {i["target"]: len(i["paths"]) for i in rows}
        assert sum(counts.values()) == {"off": 4, "on": 6, "lanes": 8}[key]
        result[key] = dict(paths=counts, queries=len(summaries), snapshot=response["snapshot"])
    return result


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps(check(Path(sys.argv[1])), sort_keys=True))
