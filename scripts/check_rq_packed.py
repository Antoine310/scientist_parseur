"""Binary cast and packed row micro-oracle."""
from pathlib import Path
from scripts.check_conservation import write_json
from scripts.run_integral_conversion_chains import simulate_fixture


def simulate(out):
    fixture = Path("tests/fixtures/rq_packed.sv").resolve()
    receipt, log = simulate_fixture(out.resolve(), fixture, fixture.with_stem("rq_packed_tb"))
    rows = [list(map(int, row.split()[1:])) for row in log.splitlines() if row.startswith(b"ROW ")]
    assert rows == [[x, k, x, 3*k] for k in range(2) for x in range(128)]
    write_json(out / "packed.json", dict(receipt, rows=len(rows)))
