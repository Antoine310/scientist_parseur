"""Transfer whole-word models to the pinned standalone APU dispatcher."""
import argparse
import subprocess
from pathlib import Path

from rtlprep.census_query import file_sha
from rtlprep.completeness import write_json
from rtlprep.vector_transitions import compile_vectors, predict_word
from scripts.check_slice_writers import FIX, inputs, measure
from scripts.run_integral_conversion_chains import simulate_fixture

TOP = "cv32e40p_apu_disp"
REV = "b353438ff469c030c89f6804f3b24a2852880e8b"
BLOB = "94ca9bcbdbded0e1dd5ad518133fcffd20c42952"
NAMES = ("addr_inflight", "addr_waiting", "apu_lat")


def check(root, out):
    root, out = root.resolve(), out.resolve()
    assert not out.is_relative_to(root)
    source = root / "rtl" / (TOP + ".sv")

    def verify():
        def git(*args):
            return subprocess.check_output(["git", "-C", root, *args], text=True).strip()
        assert git("rev-parse", "HEAD") == REV and git("hash-object", source) == BLOB

    verify()
    measure(source, out, root=root)
    args = inputs(out / "slang")
    assert args[1]["configuration"]["opened_files_sha256"] == {"rtl/"+source.name: file_sha(source)}
    models = compile_vectors(*args)
    assert {r["target"]: r.get("width", r.get("reason")) for r in models["items"]} == {
        TOP+"."+k: v for k, v in zip((*NAMES, "valid_inflight", "valid_waiting"),
                                    (6, 6, 2, "outside_vector_layout", "outside_vector_layout"))}
    sim, trace = simulate_fixture(out, source, FIX / "apu_transfer_tb.sv")
    rows = [line.split()[1:] for line in trace.splitlines() if line.startswith(b"APU ")]
    assert len(rows) == 320
    prior = [0, 0, 0]
    results = []
    for i, row in enumerate(rows):
        n, k, grant, lat, addr, req, d0, d1, clk, reset_n, q0, q1, q2 = [
            int(s, 10 if j < 2 else 2) for j, s in enumerate(row)]
        assert (n, k) == divmod(i, 5)
        assert (clk, reset_n, grant, req) == (k != 4, k != 4, k != 0, k < 3)
        assert (addr, lat) == (n if k < 2 else 63-n, [n % 4, n % 4, 0, 3, 3][k])
        assert (d0, d1) == [(0, 0), (n, 0), (63-n, n), (63-n, n), (63-n, n)][k]
        expected = [[0, 0, n % 4], [n, 0, n % 4], [63-n, n, 0], [63-n, n, 0], [0, 0, 0]][k]
        pins = dict(zip(NAMES, prior), rst_ni=reset_n, valid_req=req, addr_inflight_dn=d0,
                    addr_waiting_dn=d1, apu_lat_i=lat)
        values = {TOP+"."+name: val for name, val in pins.items()}
        predictions = [predict_word(models, TOP+"."+name, values) for name in NAMES]
        assert [p["post"] for p in predictions] == [q0, q1, q2] == expected
        results.append(predictions)
        prior = [q0, q1, q2]
    verify()
    write_json(out / "transfer.json", dict(revision=REV, blob=BLOB, models=models, simulation=sim,
               trace_sha256=file_sha(out / "simulation.log"), results=results))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    check(**vars(parser.parse_args()))
