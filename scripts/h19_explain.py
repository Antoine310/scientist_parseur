"""Read one target in an isolated priority rule from a pinned, elaborated process."""
import argparse
from pathlib import Path

from rtlprep.local_priority import compile_rules, explain
from rtlprep.priority_display import display
from scripts.h19_oracle import panel, PINS


def lookup(reports: Path, root: Path, stem: str, owner: str, process: int,
           target: str | None, cell: int | None) -> str:
    design, ref, delivery, owners = panel(reports, root, stem)
    rule, = compile_rules(design, root, ref, delivery, owners, {(owner, process)})
    if target is None and cell is None:
        return display(rule)
    if target not in rule["targets"]:
        raise ValueError("foreign target")
    return explain(rule, target, cell)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reports", type=Path)
    p.add_argument("root", type=Path)
    p.add_argument("stem", choices=sorted(PINS))
    p.add_argument("instance")
    p.add_argument("process", type=int)
    p.add_argument("target", nargs="?")
    p.add_argument("cell", type=int, nargs="?")
    args = p.parse_args()
    if (args.target is None) != (args.cell is None):
        p.error("supply target and cell together or neither")
    try:
        print(lookup(args.reports, args.root.resolve(), args.stem, args.instance,
                     args.process, args.target, args.cell))
    except ValueError as exc:
        p.error(f"unqualified query: {exc}")
