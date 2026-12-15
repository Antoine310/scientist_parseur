"""Reconcile local reset parameter receipts with both elaborated OpenTitan flops."""
import argparse
from pathlib import Path

from rtlprep.census_query import file_sha
from rtlprep.completeness import write_json
from rtlprep.vector_transitions import compile_vectors, predict_word
from scripts.check_local_writers import inputs
from scripts.prepare_heldout_rtl_views import PRIM, UNITS, check_sources
from scripts.run_integral_conversion_chains import ROOT, simulate_fixture


def check(root, census, out):
    root, out = root.resolve(), out.resolve()
    if out.is_relative_to(root):
        raise ValueError("use a separate report directory")
    check_sources(root)
    out.mkdir(parents=True)
    args = inputs(census / "prim_count/slang")
    files = UNITS["prim_count"][2]
    cfg = args[1]["configuration"]
    assert cfg["defines"] == ["SYNTHESIS"] and cfg["declared_sources"] == list(files)
    assert all(file_sha(root / f) == cfg["opened_files_sha256"][f] for f in files)
    models = compile_vectors(*args, parameters=True)
    sim, trace = simulate_fixture(out, root / files[-1], ROOT / "tests/fixtures/word_reset_tb.sv",
                                  dependencies=["-DSYNTHESIS", "-I" + str(root / PRIM),
                                                *(root / name for name in files[:-1])])
    rows = [line.split()[1:] for line in trace.splitlines() if line.startswith(b"WORD ")]
    assert len(rows) == 8
    results = []
    prior = [0, 3]
    for i, row in enumerate(rows):
        n, reset_n, d0, d1, q0, q1 = [int(x, 10 if k == 0 else 2) for k, x in enumerate(row)]
        assert (n, 1-reset_n) == divmod(i, 2) and (d0, d1) == (n, 3-n)
        for k, observed in enumerate((q0, q1)):
            path = f"prim_count.gen_cnts[{k}].u_cnt_flop."
            target = path + "q_o"
            result = predict_word(models, target, {target: prior[k], path+"rst_ni": reset_n, path+"d_i": (d0, d1)[k]})
            assert result["post"] == observed == ((n, 3-n) if reset_n else (0, 3))[k]
            prior[k] = observed
            results.append({"target": target, "reset_n": reset_n, **result})
    check_sources(root)
    write_json(out / "reset.json", {"models": models, "simulation": sim, "results": results,
                                    "trace_sha256": file_sha(out / "simulation.log")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "census", "out"):
        parser.add_argument(name, type=Path)
    check(**vars(parser.parse_args()))
