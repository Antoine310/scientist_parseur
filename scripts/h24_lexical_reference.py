"""External ground truth. Never include these rows in the reader's input."""
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from rtlprep.raw_anchors import lex, source_bytes
from scripts.h21_audit import load


def reference(views: dict, root: Path) -> list:
    ref, anchors = views["census"], views["anchors"]
    require(all(ref[k] == anchors[k] for k in ("configuration_id", "population_sha256"))
            and len(anchors["files"]) == len(ref["files"]), "foreign reference")
    result = []
    for name, old in zip(ref["files"], anchors["files"]):
        checksum = ref["configuration"]["files"][name]
        raw = source_bytes(root, name, checksum)
        tokens, diag = lex(raw)
        require(not diag and digest(list(tokens.items())) == old["tokens_sha256"]
                and len(tokens) == old["tokens"], "changed raw stream")
        rows = [[pos, word, kind, line, col] for (line, col), (pos, kind, word) in tokens.items()]
        result.append(dict(file=name, sha256=checksum, size=len(raw), rows=rows))
    return result


if __name__ == "__main__":
    reports, root, stem, _, target = sys.argv[1:]
    result = reference(load(Path(reports), stem), Path(root).resolve())
    with Path(target).open("xb") as f:
        f.write(encode(result))
    print(stem, digest(result), sum(len(x["rows"]) for x in result), sum(x["size"] for x in result))
