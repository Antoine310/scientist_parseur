"""Strict development pilot boundary between model and evaluator files."""
from pathlib import Path

from .native_ledger import require

RAW = frozenset({"pilot.sv", "questions.json"})
INDEX = RAW | {"index.json"}
CONDITIONS = {"A": RAW, "B": INDEX, "C": INDEX | {"delivery.json", "chains.json", "tools.json"}}


def verify(root: Path) -> None:
    require({p.name for p in root.iterdir()} == set(CONDITIONS), "condition set")
    for condition, expected in CONDITIONS.items():
        folder = root/condition
        require(not folder.is_symlink() and folder.is_dir(), "folder")
        require({p.name for p in folder.iterdir()} == expected, "unexpected pilot file")
        for name in expected:
            path = folder/name
            require(path.is_file() and not path.is_symlink(), "pilot path")
            if name in INDEX:
                source = root/("A" if name in RAW else "B")/name
                require(path.read_bytes() == source.read_bytes(), "changed shared input")
