"""Verify generated word identities and a runtime selector against independent domains."""
import argparse
from collections import Counter
from pathlib import Path

from rtlprep.capture_omissions import at
from rtlprep.index_domains import analyze
from scripts.check_slice_writers import inputs, write_json


def check(census, mixed, out):
    out.mkdir(parents=True)
    ast, report, index, _ = inputs(census / "slang")
    bank = analyze(ast, report, index)
    counters = Counter()
    for row in bank["items"]:
        proof = row["index_domain"]
        i, = proof["certain"]
        assert proof["possible"] == [i] and not proof["out_of_bounds"]
        assert proof["inner_lsb_first"] == list(range(32))
        assert proof["kind"] == ("elaborated" if i else "literal")
        counters[i, row["source"]["line"]] += 1
    assert counters == Counter((i, line) for i in range(32) for line in ([131, 133, 134] if i else [119, 122]))
    write_json(out / "bank.json", bank)
    row = next(r for r in report["items"] if r["family"] == "assignment" and r["source"]["line"] == 131)
    at(ast, row["ast_path"])["left"]["selector"]["constant"] = "0"
    mutant = analyze(ast, report, index)
    bad, = [r for r in mutant["items"] if "domain_refusal" in r]
    assert bad["id"] == row["id"] and bad["domain_refusal"] == "iteration_mismatch"
    sample = analyze(*inputs(mixed / "slang")[:3])
    dyn, = [r for r in sample["items"] if r["source"]["line"] == 9]
    assert dyn["index_domain"] == dict(kind="binary_domain", signal="slice_writers.selector",
                                        width=3, possible=list(range(8)), certain=[], out_of_bounds=[], inner_lsb_first=[])
    write_json(out / "dynamic.json", sample)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("census", "mixed", "out"):
        parser.add_argument(name, type=Path)
    check(**vars(parser.parse_args()))
