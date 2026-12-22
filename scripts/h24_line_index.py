"""Producer only. Store the separate widths index before sending any request."""
from pathlib import Path
import sys

from rtlprep.line_index import line_index
from rtlprep.operator_lookup import encode
from scripts.h24_lexical import pinned


if __name__ == "__main__":
    root, stem, folder = sys.argv[1:]
    location = Path(folder)
    syntax = pinned(location, stem, 566)
    index = line_index(Path(root).resolve(), syntax["census"]["configuration"])
    with (location/"lines.json").open("xb") as target:
        target.write(encode(index))
