"""Offline materialization for the optional, single-view MCP service."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from rtlprep.context_delivery import site_view
from rtlprep.operator_lookup import encode
from rtlprep.write_context import write_view
from scripts.h21_audit import load
from scripts.h24_lexical import pinned
from scripts.h25_text import snapshot_for


def prepare(view: str, stem: str, folder: Path, reports: Path | None = None) -> dict:
    if view == "sites" and reports is not None:
        data = load(reports, stem)
        return site_view(pinned(folder, stem, 564), data["census"], data["positions"])
    if view == "writes":
        return write_view(pinned(folder, stem, 565), pinned(folder, stem, 564))
    if view == "text":
        return snapshot_for(folder, stem)
    raise ValueError("unknown view or missing --reports for sites")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("view", choices=["sites", "writes", "text"])
    parser.add_argument("stem", choices=["cv32e40p", "cva6-rv64"])
    parser.add_argument("folder", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--reports", type=Path)
    args = parser.parse_args()
    raw = encode(prepare(args.view, args.stem, args.folder, args.reports))
    with args.target.open("xb") as f:
        f.write(raw)
    print(sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
