"""Audit lookup ambiguity for every active occurrence, including macro sites."""
from collections import Counter
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.scope_values import resolve


def run(root):
    out = {}
    for family in ("scope-values", "scope-array"):
        for tag, doc in json.loads((root/(family+".json")).read_bytes()).items():
            counts = Counter()
            for path, row in doc["instances"].items():
                f, line, column = row["site"]
                args = doc, doc["snapshot"], f, line
                site = resolve(*args)
                require(path in site["candidates"], "missing site")
                exact = resolve(*args, path=path, column=column)
                require(exact["status"] == "unique" and exact["candidates"] == [path], "identity")
                counts[site["status"]] += 1
                if column is None:
                    require(resolve(*args, path=path, column=1)["status"] == "unknown_column",
                            "fabricated macro column")
            out[family+"/"+tag] = counts
    return out


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])/"rq-o8-views"), sort_keys=True))
