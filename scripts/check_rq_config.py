"""Reconstruct both elaborated configuration words from independent bit reads."""
from pathlib import Path
from scripts.check_rq_population import CVA6, load, write_json
from scripts.run_cva6_compressed_decoder import WRAPPER, verify_pinned_sources
from scripts.run_integral_conversion_chains import simulate_fixture


def simulate(out, root):
    files, revision = verify_pinned_sources(root)
    receipt, log = simulate_fixture(out.resolve(), WRAPPER, Path("tests/fixtures/rq_config_tb.sv").resolve(),
                                    dependencies=files)
    rows = [s.split()[1:] for s in log.decode().splitlines() if s.startswith("BIT ")]
    assert len(rows) == 17270 and all(row == [str(i), row[1], row[1]] and row[1] in "01"
                                     for i, row in enumerate(rows))
    values = load(out / (CVA6+".json"))["facts"]
    for field, column in (("SelectedCfg", 1), ("CVA6Cfg", 2)):
        record, = [v for v in values.values() if v.get("name") == field]
        assert record["width"] == len(rows)
        assert int(record["hex"], 16) == int("".join(row[column] for row in reversed(rows)), 2)
    write_json(out / "config.json", dict(receipt, revision=revision, positions=len(rows)))
