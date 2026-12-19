"""Factor the effects of optional line widths and fragment classification."""
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.line_index import line_index
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.h21_audit import load
from scripts.h24_lexical import measure, pinned, REFERENCE
from scripts.h24_lexical_reference import reference


def run(reports: Path, root: Path, stem: str, folder: Path) -> dict:
    syntax = pinned(folder, stem, 566)
    extra = pinned(folder, stem, 567)
    ref = syntax["census"]
    index = line_index(root, ref["configuration"])
    require(index["configuration_id"] == ref["configuration_id"] == extra["configuration_id"]
            and ref["files"] == sorted(ref["configuration"]["files"]) == extra["files"]
            and ref["population_sha256"] == extra["population_sha256"], "crossed inputs")
    expected = reference(load(reports, stem), root)
    require(digest(expected) == REFERENCE[stem], "oracle drift")
    request = dict(tokens=syntax["tokens"], files=ref["files"], physical=extra["rows"],
                   configuration_id=index["configuration_id"])
    result = dict(schema="h24_coordinates_v1", configuration_id=ref["configuration_id"],
                  population_sha256=ref["population_sha256"], reference=REFERENCE[stem],
                  index_sha256=digest(index), index_bytes=len(encode(index)),
                  lines=sum(map(len, index["widths"])))
    for mode in ("categories", "coordinates", "both"):
        fields = dict(request, classify=mode != "coordinates")
        if mode != "categories":
            fields["lines"] = index
        result[mode] = measure(fields, expected, root, reader="coordinate")
    return result


if __name__ == "__main__":
    reports, root, stem, folder, target = sys.argv[1:]
    result = run(Path(reports), Path(root).resolve(), stem, Path(folder))
    with Path(target).open("xb") as f:
        f.write(encode(result))
    print(stem, digest(result), result["index_bytes"])
    for mode in ("categories", "coordinates", "both"):
        print(mode, result[mode]["total"])
