"""Compare the physical observations at every raw H22 code 00 start."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from rtlprep.raw_origins import collect, summary
from scripts.h19_oracle import panel
from scripts.h22_inputs import PINS as H21
from scripts.h23_language import PINS as H22


# Frozen syntax output and pre-registered independent H21/source witness.
PINS = {
    "cv32e40p": ("040a03548559e5fea44bcd1edbb58891da1c19921b64b3ad66eb4831a0d949ae",
                 "e4752dd7b1892e4e5b8f274fda330037127a42da020c073edf8d757d4544f95e"),
    "cva6-rv64": ("a4ef486586dc7f64293efa952b9c8a146df60eac8e0bc08fcd52586c3f27a5c2",
                  "c4c5a14536004e8e75a2fd9b7e12362a57b2d5276238514a17be79678591353a"),
}


INDIRECT = {
    "cv32e40p": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945",
    "cva6-rv64": "4c455d9f8bd56146d177b573404c90e596438721213266101aa5917bce8c5586",
}


def verify(result: dict, expected: str, indirect: str) -> None:
    require(digest(result["rows"]) == expected, "changed physical evidence")
    require(digest(result["indirect_directives"]) == indirect, "indirect directive drift")
    require(result["counts"] == summary(result["rows"]), "changed physical totals")


def run(reports: Path, root: Path, stem: str, folder: Path) -> dict:
    syntax_pin, expected = PINS[stem]
    data = []
    for number, pin in [(561, H21[stem][0]), (564, H22[stem][0]), (566, syntax_pin)]:
        path = folder / f"{number}.json"
        require(path.stat().st_size <= 96*1024**2, "oversized input")
        raw = path.read_bytes()
        require(sha256(raw).hexdigest() == pin, f"foreign input {number}")
        data.append(json.loads(raw))
    design, ref, _, _ = panel(reports, root, stem)
    ref.pop("source_fingerprint")
    require(ref == data[2]["census"], "census drift")
    result = collect(design, root, *data)
    verify(result, expected, INDIRECT[stem])
    return result


if __name__ == "__main__":
    reports, root, stem, folder, target = sys.argv[1:]
    result = run(Path(reports), Path(root).resolve(), stem, Path(folder))
    with Path(target).open("xb") as f:
        f.write(encode(result))
    print(stem, digest(result), result["counts"], len(result["indirect_directives"]))
