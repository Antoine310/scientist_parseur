"""Metamorphic controls on copies, never edited RTL or admissions."""
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.port_query import ascend
from scripts.rtl_blocks import retrieve


def controls(query, steps):
    first, second, *tail = steps
    alias = "synthetic_alias"
    parent = first["parent"]
    mutations = {
        "rename": [dict(first, signal=parent+"."+alias), dict(second, port=alias), *tail],
        "broken_name": [dict(first, signal=parent+"."+alias), second, *tail],
        "same_name_other_symbol": [first, dict(second, consumer_symbol=[parent, -1]), *tail],
        "duplicate": [first, second, second, *tail],
        "excluded": [first, dict(second, refusal="synthetic_refusal"), *tail],
        "other_parent": [*steps, dict(second, instance="other."+parent.split(".")[-1])],
    }
    out = {}
    for key, items in mutations.items():
        result = ascend(items, *query)
        out[key] = [result["stop"], len(result["steps"])]
        if key == "rename":
            require(result["steps"][-1]["signal"] == steps[-1]["signal"], "changed endpoint")
    ok = ["depth_reached", query[-1]]
    require(out == dict(rename=ok, broken_name=["unresolved", 1],
                        same_name_other_symbol=["symbol_mismatch", 1],
                        duplicate=["ambiguous", 1], excluded=["synthetic_refusal", 1],
                        other_parent=ok), "mutation drift")
    return out


def run(rows):
    results = {}
    for key, row in rows.items():
        path, port, _ = row["query"]
        name = path.split(".")[-1]
        files = {f"{i}.sv": f"module m{i}; leaf {name}(.{port}(s{i})); endmodule"
                 for i in range(2)}
        hits = retrieve(files, [(path, port)])
        require(hits["candidates"] == {name: 2} and hits["excerpt"].keys() == files.keys(),
                "lost lexical collision")
        results[key] = dict(controls=controls(row["query"], row["steps"]),
                            lexical=hits["candidates"])
    return results


if __name__ == "__main__":
    data = json.loads((Path(sys.argv[1])/"rq-o8-views/routes.json").read_bytes())
    print(json.dumps(run(data), sort_keys=True))
