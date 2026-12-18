"""Profile comparison against the path oracle, including repeated overrides."""
import json

from rtlprep.native_ledger import require
from rtlprep.scope_values import elaborate
from scripts.parent_oracles import oracle
from scripts.parent_panel import sources


def run():
    results = {}
    for tag in (0, 1):
        doc = elaborate(sources(tag), "fabric")
        rows = doc["instances"]
        expected = oracle(tag)["paths"]
        require({p: v["module"] for p, v in rows.items()} == expected, "path set")
        values = {(p, k): (v["value"], v["width"], v["signed"])
                  for p, row in rows.items() for k, v in row["parameters"].items()}
        wanted = {(p, "TAG"): (tag, 1, False) for p in ("fabric", "fabric.s")}
        for p, module in expected.items():
            if module == "bit_cell":
                wanted[p, "FLIP"] = (int(p.endswith(".tail")), 1, False)
        require(values == wanted, "parameter drift")
        results[str(tag)] = doc
    require(results["0"]["snapshot"] != results["1"]["snapshot"], "profile collision")
    return results


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True))
