"""Reconcile the frozen unassessed population of the #373 whole core."""
from collections import Counter
from pathlib import Path
import sys

from rtlprep.completeness import write_json
from rtlprep.rq_core_fields import audit
from scripts.check_local_writers import inputs, load
from scripts.check_rq_core import POPULATION

DENOMINATOR = "9dbf188c0677500ec80689acb34f997b3ca20b23975de8d7614c33d104866b4e"


def check(folder, root, out):
    ast, report, index, _ = inputs(folder)
    assert report["reference_population_sha256"] == POPULATION
    result = audit(ast, report, index, load(folder / "rtl_dependencies.json"), root)
    assert result["denominator"] == DENOMINATOR and len(result["families"]) == 21
    items = result["items"]
    assert len(items) == 15617 and all(t["line_sha256"] for t in items.values())
    counts = Counter(t["status"] for t in items.values())
    assert counts == dict(match=1506, partial=10662, mismatch=3, unchecked=3446)
    assert Counter(result["refused_roots"].values()) == dict(unresolved_MemberAccess=20, no_expression_root=8)
    failures = [r for r in report["items"] if items.get(r["id"], {}).get("status") == "mismatch"]
    assert sorted((r["source"]["file"], r["source"]["line"]) for r in failures) == [
        ("rtl/cv32e40p_cs_registers.sv", 460), ("rtl/cv32e40p_decoder.sv", 1660),
        ("rtl/cv32e40p_decoder.sv", 2788)]
    differences = [x for r in failures for x in items[r["id"]]["copies"] if x["status"] == "mismatch"]
    assert Counter(x["expected_labels"] for x in differences) == {32: 51, 62: 4, 92: 1, 20: 1, 29: 1}
    assert all(x["observed_labels"] == 16 and x["common_fields"] == "partial" for x in differences)
    out.mkdir(parents=True)
    write_json(out / "fields.json", result)
    print(counts)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
