"""Offline invocation from three stored views. No path to RTL or expected rows."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.h24_isolation import isolated
from scripts.h24_lexical import pinned


INDEX = {
    "cv32e40p": "b674d0d4e9d779fa6059ed660d0abb48c34b293ba772eb1099df0f2f78bb5b4f",
    "cva6-rv64": "f7e299d9ac7883ec64e6815ec9b800cdb2413eab07d92bd662e962e38e396b8c",
}


def stored_index(folder: Path, stem: str) -> dict:
    path = folder/"lines.json"
    require(path.stat().st_size <= 16*1024**2, "line index size")
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == INDEX[stem], "changed line index")
    return json.loads(raw)


def request(folder: Path, stem: str) -> dict:
    syntax = pinned(folder, stem, 566)
    extra = pinned(folder, stem, 567)
    ref = syntax["census"]
    index = stored_index(folder, stem)
    require(index["configuration_id"] == ref["configuration_id"] == extra["configuration_id"]
            and ref["files"] == sorted(ref["configuration"]["files"]) == extra["files"]
            and ref["population_sha256"] == extra["population_sha256"], "crossed inputs")
    return dict(tokens=syntax["tokens"], files=ref["files"], physical=extra["rows"],
                configuration_id=index["configuration_id"], lines=index, classify=True)


if __name__ == "__main__":
    stem, folder, target = sys.argv[1:]
    result = isolated("coordinate", request(Path(folder), stem))
    with Path(target).open("xb") as output:
        output.write(encode(result))
