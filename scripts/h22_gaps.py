"""Combine the H21 inventory, specialised views and syntax survey without reclassifying history."""
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.field_gaps import catalogue
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from rtlprep.sv_perimeter import survey
from scripts.h19_oracle import panel
from scripts.h22_inputs import read
from scripts.h22_reference import reference

PINS = {"cv32e40p": "42b4452453ee26192516f4ccaa6a32b02b3b25d35bb4339cbce34269b8f43627",
        "cva6-rv64": "2cb23d5184b61531ed6bb9126b9cc5690fc137705988b04ab09cf5b5639af444"}


def run(reports: Path, root: Path, stem: str, folder: Path) -> dict:
    views, inventory, snapshot, controls = read(reports, stem, folder)
    prior = reference(views, snapshot, controls)
    require(digest(prior) == PINS[stem], "changed H22 reference")
    result = catalogue(views, inventory, snapshot, controls)
    require(result["missing"] == prior["missing"], "gap identities")
    design, _, _, _ = panel(reports, root, stem)
    result.update(survey(design, root, views["census"], inventory))
    return result


if __name__ == "__main__":
    reports, root, stem, folder, target = sys.argv[1:]
    result = run(Path(reports), Path(root).resolve(), stem, Path(folder))
    with Path(target).open("xb") as f:
        f.write(encode(result))
    print(stem, digest(result), len(result["profiles"]))
