"""Validate the raw-side offsets against physical LF-delimited lines."""
from collections import Counter
from pathlib import Path
import sys

from rtlprep.raw_anchors import crosswalk, lex
from scripts.check_local_writers import load
from scripts.check_slice_writers import write_json


def check(cv32, cv64, native, out):
    out.mkdir(parents=True)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        ref = load(native / name)
        result = crosswalk(root, ref)
        for filename in ref["files"]:
            raw = (root / filename).read_bytes()
            starts = [0] + [j+1 for j, b in enumerate(raw) if b == 10]
            tokens, _ = lex(raw)
            for (line, column), (offset, _, text) in tokens.items():
                assert offset == starts[line-1]+column-1 and raw.startswith(text.encode(), offset)
        stats = Counter()
        for row in result["families"].values():
            stats.update(row)
        expected = ((69273, 12228, 13710, 9430, 5) if stem == "cv32e40p" else
                    (452547, 41363, 86471, 184145, 2539))
        assert result["totals"]["diagnostics"] == 0 and not stats["not_token_start"]
        assert (result["totals"]["tokens"], result["totals"]["pointed"], stats["unique_in_instance_family"],
                stats["collision"], stats["unanchored"]) == expected
        print(stem, result["totals"], stats)
        write_json(out / name, result)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
