"""Freeze lexical ancestors for all physical assignment sites, including the transfer scope."""
from collections import Counter
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from scripts.h19_oracle import PINS, oracle, panel, seal


ALL = {
    "cv32e40p": PINS["cv32e40p"],
    "cva6-rv64": "8ffefdae4dda0501974228cb52f5bbcade2dc53d1860c9d5a941beee8719c088",
}


def all_paths(reports: Path, root: Path, stem: str):
    design, ref, delivery, original = panel(reports, root, stem)
    paths = oracle(design, root, ref, delivery, set(ref["instances"]))
    old = {key: value for key, value in paths.items() if key[0] in original}
    require(seal(old) == PINS[stem], "changed H19 ancestry")
    require(seal(paths) == ALL[stem], "changed all-instance ancestry")
    return paths


if __name__ == "__main__":
    reports, root, stem = sys.argv[1:]
    paths = all_paths(Path(reports), Path(root).resolve(), stem)
    print(stem, seal(paths), len(paths), Counter(item[0] for item in paths.values()))
