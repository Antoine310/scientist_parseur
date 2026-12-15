"""Finite source-level oracle for nested guards and conflicting writers."""
import argparse
from pathlib import Path

from rtlprep.completeness import write_json
from rtlprep.guarded_transfers import compile_transfer, step
from scripts.check_guard_chain import TOP, check

PINS = ("enable", "allow", "override_i", "source", "alt")


def controls(word):
    return {f"{TOP}.{name}": word >> (4 - i) & 1 for i, name in enumerate(PINS)}


def oracle(word, initial):
    if word & 4:
        return word & 1
    if word & 24 == 24:
        return 1 - (word >> 1 & 1)
    return initial


def verify(out):
    model, views = check(out)
    transfer = compile_transfer(model, views["graph"]["register_flow"])
    assert transfer["clock"] == TOP + ".clk" and len(transfer["paths"]) == 6
    rows = []
    for n in range(64):
        result = step(transfer, controls(n), n >> 5)
        assert result["post"] == oracle(n, n >> 5)
        assert result["orders"] == ([1] if n & 24 == 24 else []) + ([2] if n & 4 else [])
        rows.append(result)
    assert len({r["path_index"] for r in rows}) == 6
    assert sum(r["orders"] == [1, 2] for r in rows) == 8
    assert sum(len(r["scheduled"]) == 2 and r["scheduled"][0] != r["post"] for r in rows) == 4
    write_json(out / "transfer.json", transfer)
    write_json(out / "truth.json", rows)
    return transfer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    verify(parser.parse_args().out)
