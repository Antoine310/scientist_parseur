"""Directed observations of the two loop targets in the pinned prim_packer."""
from pathlib import Path
from scripts.prepare_heldout_rtl_views import PRIM, check_sources
from scripts.run_integral_conversion_chains import simulate_fixture
from scripts.check_conservation import write_json


def simulate(out, root=Path("upstream_opentitan_arbiters")):
    root = root.resolve()
    check_sources(root)
    rtl = root / PRIM
    receipt, log = simulate_fixture(out.resolve(), rtl / "prim_packer.sv",
                                    Path("tests/fixtures/rq_loop_tb.sv").resolve(),
                                    dependencies=["-DSYNTHESIS", "-I"+str(rtl), rtl / "prim_count_pkg.sv", rtl / "prim_util_pkg.sv"])
    rows = [tuple(map(int, row.split()[1:])) for row in log.splitlines() if row.startswith(b"MASK ")]
    masks = {0, 2**32-1} | {(1 << i) | (1 << j) for i in range(32) for j in range(32)}
    assert len(rows) == len(masks) == 530 and {m for m, _, _ in rows} == masks
    assert all(c == m.bit_count() and k == ((m & -m).bit_length()-1 if m else 0) for m, c, k in rows)
    write_json(out / "masks.json", dict(receipt, masks=len(rows)))
