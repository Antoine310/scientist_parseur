"""Frozen H21 outputs and portable CI inputs for the follow-up audits."""
from hashlib import sha256
import json
from pathlib import Path

from rtlprep.native_ledger import require
from scripts.h21_audit import load

PINS = {
    "cv32e40p": (
        "cfb29e633b20d36e242eaea31cb66244dc6ab61049bad4ab4ceb345d02303b15",
        "193de27bdc683cbc7347f7612f4d87450eedd88b4f1f1c715d7ce666292b31c9",
        "2b89f65d3fb779de9a851aa79d8c731e581efd51b730da7fbbd677561fa48805"),
    "cva6-rv64": (
        "556316376a965c3e2de6922fc779106ec5160e82622aeefbadc9696fe4ebead9",
        "a93b8540b578e41054944adfd1d49502f05ffc60cac179728ba1bb201ce02aff",
        "5f5b993c65f1ff23fc57162d50a5f6bb4252c7113a58128289fb43c7291192fb"),
}


def read(reports: Path, stem: str, folder: Path) -> tuple:
    data = []
    for number, expected in enumerate(PINS[stem], 561):
        path = folder / f"{number}.json"
        require(path.stat().st_size <= 64 * 1024**2, "oversized H21 input")
        raw = path.read_bytes()
        require(sha256(raw).hexdigest() == expected, f"foreign H21 input {number}")
        data.append(json.loads(raw))
    return load(reports, stem), *data
