"""Measure projections against unchanged, operator-selected Slang measurements."""
import argparse
from pathlib import Path

from rtlprep.rq_population import partition, reconcile
from scripts.check_conservation import CASES, inputs, load, write_json

EXPECTED = {"prim_count": 171, "prim_packer": 170, "cv32e40p_apu_disp": 194}


def check(reports, sources, out, stage):
    out.mkdir(parents=True, exist_ok=True)
    for top, (folder, checkout, _) in CASES.items():
        base = reports / folder / "slang"
        ast, report, index, _ = inputs(base)
        assert report["configuration"]["top"] == top
        result = partition(report)
        assert len(result["items"]) == EXPECTED[top]
        assert result["families"]["binary_operator"] == dict(prim_count=36, prim_packer=35, cv32e40p_apu_disp=81)[top]
        reconcile(report, result)
        write_json(out / (top + ".json"), result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("reports", "sources", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("stage", type=int, choices=range(341, 342))
    check(**vars(parser.parse_args()))
