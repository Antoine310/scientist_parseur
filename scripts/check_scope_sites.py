"""Manual physical anchors, independent of which branches were elaborated."""
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.scope_sites import enclosing, named_blocks
from scripts.cpu_blocks import read_files
from scripts.parent_panel import sources


def run(reports, rv):
    files = read_files(reports, "cva6-rv64", rv)
    files["selector.sv"] = sources(0)["selector.sv"].decode()
    anchors = [("selector.sv", 3, 2, "tagged_path", "TAG"),
               ("selector.sv", 5, 4, "direct_path", "else"),
               ("core/ex_stage.sv", 476, 458, "fpu_gen", "CVA6Cfg.FpPresent"),
               ("core/fpu_wrap.sv", 551, 48, "fpu_gen", "CVA6Cfg.FpPresent")]
    out = []
    for file, line, first, name, condition in anchors:
        blocks = enclosing(named_blocks(files[file]), line, line)
        require(blocks is not None and len(blocks) == 1 and blocks[0]["name"] == name
                and blocks[0]["first"] == first and condition in blocks[0]["header"], "scope drift")
        out.append(dict(file=file, line=line, block=blocks[0]))
    return out


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]), Path(sys.argv[3])), sort_keys=True))
