"""Controlled representation contrast, no RTL or model execution."""
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.port_reader import verify
from rtlprep.representation import digest, project, render


def sample(count, shared):
    return project("synthetic", [
        dict(instance="top.u", parent="top", port=f"p{i:03}", direction="In",
             source=["fixture.sv", 1, None], excerpt=None, selection=None,
             signal=f"s{0 if shared else i:03}", refusal=None) for i in range(count)])


def run(enc):
    cells = []
    for n in (2, 8, 32, 128):
        for shared in (True, False):
            doc = sample(n, shared)
            sizes = {len(enc.encode_ordinary(r["signal"])) for r in doc["records"]}
            require(len(sizes) == 1, "name token lengths")
            tokens = {}
            for mode in ("R2", "R3", "R4"):
                wire = render(doc, mode)
                verify(mode, wire, digest(doc))
                tokens[mode] = len(enc.encode_ordinary(wire.decode()))
            cells.append(dict(ports=n, distinct=1 if shared else n, tokens=tokens,
                              name_tokens=sizes.pop(), projection=digest(doc)))
    require(len({c["name_tokens"] for c in cells}) == 1, "unbalanced token lengths")
    return cells


if __name__ == "__main__":
    print(json.dumps(run(tokenizer(Path(sys.argv[1]))), sort_keys=True))
