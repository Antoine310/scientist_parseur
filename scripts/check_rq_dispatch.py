"""Independent table and packed-selector oracles for the #364 configurations."""
from pathlib import Path
from scripts.check_rq_population import CVA6, load, write_json
from scripts.run_cva6_compressed_decoder import verify_pinned_sources
from scripts.run_integral_conversion_chains import simulate_fixture

# One hex digit per arm, f denotes the explicit default.
EXPECTED = {51: "012f", 54: "01234567", 154: "0123ffff", 332: "01234566",
            422: "0012", 457: "01234567", 585: "012345ff", 747: "01234567",
            80: "0123", 185: "0123", 248: "01"}


def tables(top, cases):
    result = {}
    for case in cases.values():
        line, domain = case["line"], case["domain"]
        assert "refusal" not in domain, domain
        table = "".join("f" if x == "default" else str(x) for x in domain["dispatch"])
        assert table == EXPECTED[line]
        bits = domain["bits_msb_first"]
        if top == CVA6:
            assert all(signal == top+".decoder_i.instr_i" for signal, _ in bits)
        else:
            assert bits == ([["prim_packer.flush_st", 0]] if line == 248 else
                            [["prim_packer.ack_in", 0], ["prim_packer.ack_out", 0]])
        result[line] = ([i for _, i in bits], table)
    return result


def simulate(out, root):
    files, revision = verify_pinned_sources(root)
    receipt, log = simulate_fixture(out.resolve(), files[2], Path("tests/fixtures/rq_case_tb.sv").resolve(),
                                    dependencies=files[:2])
    cases = load(out / (CVA6+".json"))["cases"]
    ordered = [v for _, v in sorted(tables(CVA6, cases).items())]
    count = 0
    for line in log.decode().splitlines():
        if line.startswith("WORD "):
            _, raw, observed = line.split()
            assert int(raw, 16) == count
            actual = ""
            for positions, table in ordered:
                code = 0
                for pos in positions:
                    code = 2*code + ((count >> pos) & 1)
                actual += table[code]
            assert observed == actual, (raw, observed, actual)
            count += 1
    assert count == 65536
    write_json(out / "dispatch.json", dict(receipt, revision=revision, words=count, selectors=len(ordered)))
