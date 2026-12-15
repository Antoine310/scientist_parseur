"""Validate the direct crossing denominator on both pinned CPUs."""
from pathlib import Path
import sys

from rtlprep.manifest import load_design
from rtlprep.native_crossings import build
from rtlprep.operator_lookup import encode
from scripts.check_local_writers import load


def check(manifests, cv32, cv64, native, ports, chains, out):
    out.mkdir(parents=True)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        data = build(load_design(manifests/name), root, load(native/name), load(ports/name), load(chains/name))
        print(stem, data["totals"])
        counts = data["totals"]
        assert (counts["excluded"], counts["paired"], counts["pairs"]) == (
            (22, 108, 1583) if stem == "cv32e40p" else (943, 490, 1231))
        assert len(data["items"]) == (782 if stem == "cv32e40p" else 4108)
        raw = encode(data)
        assert len(raw) <= 32*1024*1024
        (out/name).write_bytes(raw)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
