"""Check the panel against manual active paths and expected port expressions."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.port_reader import canonical, verify
from scripts.graph_bindings import expected
from scripts.parent_oracles import oracle
from scripts.parent_panel import manifest, sources

MODES = ("R2", "R3", "R4", "R5", "R6", "R9")


def check(doc, tag):
    paths = oracle(tag)["paths"]
    files = sources(tag)
    require(doc["scope"] == dict(profile=tag, top="fabric", level="selected",
                                 manifest=sha256(canonical(manifest(tag))).hexdigest()), "profile")
    rows = doc["records"]
    require(len(rows) == 26 and {(r["instance"], r["port"]) for r in rows} ==
            {(p, k) for p in paths if p != "fabric" for k in ("d", "q")}, "port set")
    facts = set()
    for r in rows:
        path, p, k = r["instance"], r["parent"], r["port"]
        require(path.startswith(p+".") and paths[path] == r["module"]
                and r["direction"] == {"d": "In", "q": "Out"}[k]
                and r["refusal"] is None, "path or direction")
        facts.add((paths[p], path.split(".")[-1], paths[path], k,
                   r["signal"] + (r["selection"] or "")))
        file, line, _ = r["source"]
        require(line > 0 and files[file].decode().splitlines()[line-1] == r["excerpt"], "excerpt")
    require(facts == expected(tag, True), "manual bindings")
    return len(facts)


def audit(data):
    require(set(data) == {"0", "1"}, "profiles")
    result = {}
    for key, row in data.items():
        require(set(row["views"]) == set(MODES) and row["count"] == 26, "coverage")
        result[key] = {m: check(verify(m, v.encode(), row["sha256"]), int(key))
                       for m, v in row["views"].items()}
    return result


if __name__ == "__main__":
    root = Path(sys.argv[1])
    data = json.loads((root/"compact.json").read_bytes())
    for name in ("table", "relations"):
        extra = json.loads((root/(name+".json")).read_bytes())
        require(extra.keys() == data.keys(), "profiles")
        for k, item in extra.items():
            require(item["sha256"] == data[k]["sha256"] and item["count"] == data[k]["count"]
                    and not item["views"].keys() & data[k]["views"].keys(), "mixed views")
            data[k]["views"].update(item["views"])
    print(json.dumps(audit(data), sort_keys=True))
