"""Check source bytes independently from the producer's offset table."""
from collections import Counter
from pathlib import Path
import sys

from rtlprep.manifest import load_design
from rtlprep.native_written import build
from rtlprep.operator_lookup import encode
from scripts.check_local_writers import load


def check(manifests, cv32, cv64, native, adapters, out):
    out.mkdir(parents=True)
    for name, root in (("cv32e40p.json", cv32), ("cva6-rv64.json", cv64)):
        ref, old = load(native/name), load(adapters/name)
        result = build(load_design(manifests/name), root, ref, old)
        expected = {(r["instance"], r["slot"]): r["reason"] for r in old["items"]
                    if r["role"] == "body"}
        assert len(expected) == (11 if root == cv32 else 565)
        files, stats = {}, Counter()
        for row in result["items"]:
            assert expected.pop((row["instance"], row["slot"])) == row["previous"]
            stats[row["previous"], row["status"], row.get("reason", "")] += 1
            if row["status"] == "refused":
                continue
            words = row["words"]
            assert 0 < row["pivot"] < len(words)-1
            f = words[0][0][0]
            if f not in files:
                files[f] = (root/ref["files"][f]).read_bytes().split(b"\n")
            lines = files[f]
            last = (0, 0)
            for (file, line, col), word in words:
                assert file == f and last <= (line, col)
                parts = word.encode().split(b"\n")
                for i, part in enumerate(parts):
                    start = col-1 if i == 0 else 0
                    assert lines[line-1+i][start:start+len(part)] == part
                last = (line+i, start+len(part)+1)
        assert not expected
        print(name, sorted(stats.items()))
        (out/name).write_bytes(encode(result))


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
