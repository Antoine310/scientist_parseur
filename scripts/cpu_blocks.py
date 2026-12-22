"""CPU R1b. Read only the input checksums from the historical receipt."""
import argparse
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.raw_anchors import source_bytes
from scripts.paired_cpu import CASES
from scripts.rtl_blocks import measure, message, retrieve


def read_files(reports, stem, root):
    manifest = json.loads((reports/"rq-nba-decisions"/(stem+".json")).read_bytes())["checksums"]
    return {f: source_bytes(root, f, sha).decode() for f, sha in manifest.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", type=Path)
    parser.add_argument("cv32", type=Path)
    parser.add_argument("rv64", type=Path)
    op = parser.add_mutually_exclusive_group(required=True)
    op.add_argument("--emit", nargs=2, metavar=("DESIGN", "QUESTION"))
    op.add_argument("--audit", type=Path)
    args = parser.parse_args()
    roots = {"cv32e40p": args.cv32, "cva6-rv64": args.rv64}
    if args.emit:
        stem, key = args.emit
        require(stem in CASES and key in CASES[stem], "unknown request")
        targets = CASES[stem][key]
        files = read_files(args.reports, stem, roots[stem])
        sys.stdout.buffer.write(message(targets, retrieve(files, targets)))
        return
    enc = tokenizer(args.audit)
    result = {}
    for stem, root in roots.items():
        files = read_files(args.reports, stem, root)
        rows = measure(files, CASES[stem], enc)
        result.update({f"{stem}/{k}": row for k, row in rows.items()})
    require(len(result) == 6, "CPU population")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
