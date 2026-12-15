"""Exhaustive grouped question oracle using sorted records."""
from collections import Counter
from itertools import groupby
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.operator_lookup import OperatorLookup, encode
from scripts.check_local_writers import load
from scripts.check_slice_writers import write_json


def measure(ref, report):
    checksum = digest(report)
    index = OperatorLookup(ref, report, checksum)
    result = dict(index.identity, modes={})
    records = [(p, r) for p, rows in report["items"].items() for r in rows]
    for mode in ("line", "column", "slot"):
        def key(pair):
            path, row = pair
            if mode == "slot":
                return path, row["slot"]
            return path, *row["location"][:2 if mode == "line" else 3]

        eligible = [r for r in records if mode == "slot" or r[1]["status"] == "matched"]
        questions, sites = Counter(), Counter()
        peak = total = 0
        for address, group in groupby(sorted(eligible, key=key), key):
            rows = [row for _, row in group]
            path = address[0]
            if mode == "slot":
                reply = index.query(path, slot=address[1])
            else:
                reply = index.query(path, file=ref["files"][address[1]], line=address[2],
                                    column=address[3] if mode == "column" else None)
            assert reply["count"] == len(rows)
            names = sorted(r["operation"] for r in rows)
            if rows[0]["status"] != "matched":
                expected = "unqualified"
            elif names[0] != names[-1]:
                expected = "ambiguous"
            else:
                expected = "unique" if len(rows) == 1 else "consensus"
            assert reply["status"] == expected
            assert reply.get("operation") == (names[0] if expected in ("unique", "consensus") else None)
            if expected == "unique":
                assert reply["slot"] == rows[0]["slot"] and reply["token"] == rows[0]["token"]
            elif len(rows) > 1:
                assert "slot" not in reply
            size = len(encode(reply))
            peak = max(size, peak)
            total += size
            questions[expected] += 1
            sites[expected] += len(rows)
        result["modes"][mode] = dict(questions=dict(questions), sites=dict(sites),
                                     unaddressable=len(records)-len(eligible), bytes=total, peak=peak)
    return result


def check(native, operators, out):
    out.mkdir(parents=True)
    for stem in ("cv32e40p", "cva6-rv64"):
        name = stem+".json"
        result = measure(load(native / name), load(operators / name))
        print(stem, result["modes"])
        write_json(out / name, result)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
