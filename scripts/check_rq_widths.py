"""Independent arithmetic oracle for the binary width fixture."""
from pathlib import Path

from scripts.check_conservation import write_json
from scripts.run_integral_conversion_chains import simulate_fixture


def simulate(out):
    fixture = Path("tests/fixtures/rq_width.sv").resolve()
    receipt, log = simulate_fixture(out.resolve(), fixture, fixture.with_stem("rq_width_tb"))
    rows = [list(map(int, line.split()[1:])) for line in log.splitlines() if line.startswith(b"WORD ")]
    assert rows == [[x, (x if x < 8 else x-16) % 64, x, x % 4] for x in range(16)]
    write_json(out / "widths.json", dict(receipt, words=rows))
