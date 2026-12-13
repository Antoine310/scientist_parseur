"""Cross-tabulate direct fields, raw source spans and separate local facts."""
from collections import Counter
from pathlib import Path
import sys

from rtlprep.completeness import write_json
from rtlprep.rq_core_local import recover
from scripts.check_local_writers import inputs, load
from scripts.check_rq_core_fields import DENOMINATOR


def check(folder, fields, root, out):
    ast, report, _, _ = inputs(folder)
    base = load(fields)
    assert base["denominator"] == DENOMINATOR
    result = recover(ast, report, base, root)
    facts = result["facts"]
    assert facts.keys().isdisjoint(result["refusals"])
    assert facts.keys() | result["refusals"].keys() == base["items"].keys()
    assert len(result["fragments"]) == 13970
    counts = Counter(v["evidence"] for v in facts.values())
    assert counts == dict(binary_positions=4739, packed_element=1254, packed_range=724,
                          elaborated_value=676, iteration_value=543, recomputed_binary=296,
                          active_generate=214, iteration_sequence=27, genvar_declaration=24,
                          packed_alias=1)
    alias, = [v for v in facts.values() if v["evidence"] == "packed_alias"]
    assert alias["width"] == 768 and alias["fields"] == {
        "pmpaddr": dict(width=512, offset=256), "pmpcfg_packed": dict(width=128, offset=128),
        "pmpcfg": dict(width=128, offset=0)}
    assert Counter(t["branch"] for t in facts.values() if t["evidence"] == "active_generate") == {
        "IfTrue": 178, "IfFalse": 36}
    out.mkdir(parents=True)
    write_json(out / "local.json", result)
    print(counts)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
