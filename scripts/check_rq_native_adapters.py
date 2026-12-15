"""Inspect the delivery refusals by AST role and output root."""
from pathlib import Path
import sys

from rtlprep.manifest import load_design
from rtlprep.native_adapters import build
from rtlprep.operator_lookup import encode
from scripts.check_local_writers import load


def check(manifests, cv32, cv64, native, ports, delivery, out):
    out.mkdir(parents=True)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        data = build(load_design(manifests/name), root, load(native/name), load(ports/name), load(delivery/name))
        print(stem, data["totals"])
        adapters, body = (358, 11) if stem == "cv32e40p" else (1284, 565)
        assert data["totals"] == dict(output_adapter=adapters, body_residual=body)
        raw = encode(data)
        assert len(raw) <= 32*1024*1024
        (out/name).write_bytes(raw)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
