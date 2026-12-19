"""Local display sizes from h19_check artifacts, without model calls."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.local_priority import explain
from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.priority_display import display


def measure(folder: Path, ranks: Path) -> dict:
    enc = tokenizer(ranks)
    expected = json.loads((folder/"evidence.json").read_bytes())["inputs"]
    sizes = {}
    for key in ("fwd", "mux", "ptr", "down"):
        path = folder/f"{key}.json"
        data = path.read_bytes()
        require(sha256(data).hexdigest() == expected[path.name], "changed replay")
        rule = json.loads(data)
        full = "\n\n".join(explain(rule, name, i) for name, g in rule["targets"].items()
                           for i in range(g["cells"]))
        require(sha256(full.encode()).hexdigest() == expected[f"{key}.txt"], "changed display")
        sizes[key] = dict(per_cell_all=len(enc.encode_ordinary(full)),
                          grouped=len(enc.encode_ordinary(display(rule))))
    return sizes


if __name__ == "__main__":
    print(json.dumps(measure(*map(Path, sys.argv[1:])), sort_keys=True))
