"""Audit qualified structural input chains against direct RTL transcriptions."""
import json
from pathlib import Path
import re
import sys

from rtlprep.native_ledger import require
from rtlprep.port_query import ascend
from scripts.paired_cpu import load
from scripts.route_answers import ANSWERS
from scripts.route_cases import CASES


def read(reports, stem):
    return json.loads((reports/"rq-nba-decisions"/(stem+".json")).read_bytes())


def check(reports, roots):
    out = {}
    for stem, root in roots.items():
        doc, files = load(stem, reports, root)
        data = read(reports, stem)
        for key, query in CASES[stem].items():
            result = ascend(data["items"], *query)
            require(result["stop"] == "depth_reached", "incomplete route")
            formal = query[1]
            for row, (signal, file, line) in zip(result["steps"], ANSWERS[key], strict=True):
                i, n, _ = row["source"]
                require((data["files"][i], n) == (file, line) and row["port"] == formal
                        and row["signal"] == row["parent"]+"."+signal, "route mismatch")
                raw = files[file].splitlines()[line-1].split("//")[0]
                expr = r"\("+re.escape(signal)+r"\)"
                if signal == formal:
                    expr = "(?:"+expr+")?"
                require(re.fullmatch(r"\."+re.escape(formal)+expr+",?", "".join(raw.split())),
                        "manual anchor")
                formal = signal
            out[key] = dict(scope=doc["scope"], query=query, **result)
    require(out.keys() == ANSWERS.keys(), "route population")
    return out


if __name__ == "__main__":
    reports, core, rv, _ = map(Path, sys.argv[1:])
    print(json.dumps(check(reports, {"cv32e40p": core, "cva6-rv64": rv}), sort_keys=True))
