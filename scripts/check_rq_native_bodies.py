"""Check register macro and assignment partitions."""
from pathlib import Path
import sys

from rtlprep.manifest import load_design
from rtlprep.native_register_bodies import bodies
from scripts.check_local_writers import load
from scripts.check_slice_writers import write_json


def verify(result, reports):
    headers = {(p, r["slot"]) for p, g in reports["macro"]["items"].items() for r in g if r["status"] == "header"}
    assignments = {(p, r["slot"]) for p, g in reports["writes"]["items"].items() for r in g}
    expected = {(p, c) for p, g in reports["processes"]["relations"].items()
                for c, j in g if (p, j) in headers and (p, c) in assignments}
    total = len(expected)
    for path, group in result["items"].items():
        for row in group:
            headers.remove((path, row["slot"]))
            assert row["status"] == "expanded"
            assert row["tokens"][0] == "always_ff" and row["tokens"][-1] == "end"
            assert [i for i, word in enumerate(row["tokens"]) if word == "<="] == [
                r["operator"] for r in row["assignments"]]
            for r in row["assignments"]:
                expected.remove((path, r["slot"]))
                assert r["start"] < r["operator"] < r["end"]-1
    assert not headers and not expected
    return total


def check(manifests, cv32, cv64, reports, out):
    out.mkdir(parents=True)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        data = {k: load(reports / ("rq-native-"+k) / name) for k in ("census", "writes", "processes", "macro")}
        result = bodies(load_design(manifests / name), root, data["census"], data["writes"],
                        data["processes"], data["macro"])
        print(stem, result["totals"])
        assert verify(result, data) == (278 if stem == "cva6-rv64" else 0)
        write_json(out / name, result)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
