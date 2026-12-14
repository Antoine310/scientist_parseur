"""Bounded operator lookup in pinned native artifacts, without a frontend."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

from .completeness_reference import digest
from .native_ledger import require

MAX_REPLY = 2048


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


class OperatorLookup:
    def __init__(self, census, report, checksum):
        require(digest(report) == checksum, "changed operator artifact")
        require(digest(census["configuration"]) == report["configuration_id"] == census["configuration_id"]
                and digest(census["instances"]) == report["population_sha256"] == census["population_sha256"]
                and sorted(census["configuration"]["files"]) == census["files"], "foreign operator census")
        self.identity = dict(configuration_id=report["configuration_id"],
                             population_sha256=report["population_sha256"], report_sha256=checksum)
        self.files = census["files"]
        self.checksums = census["configuration"]["files"]
        self.slots = {}
        self.addresses = defaultdict(list)
        require(report["items"].keys() <= census["instances"].keys(), "foreign instance")
        for path, block in census["instances"].items():
            rows = report["items"].get(path, [])
            require([r["slot"] for r in rows] == [i for i, site in enumerate(block["sites"])
                    if site[0] in ("binary_operator", "unary_operator")], "operator partition")
            for row in rows:
                self.slots[path, row["slot"]] = row
                if row["status"] == "matched":
                    file, line, col = row["location"]
                    require(0 <= file < len(self.files) and line > 0 and col > 0, "bad operator location")
                    self.addresses[path, self.files[file], line, None].append(row)
                    self.addresses[path, self.files[file], line, col].append(row)

    def query(self, instance, *, file=None, line=None, column=None, slot=None):
        answer = dict(self.identity, instance=instance, scope="matched_operator_identity")
        if slot is not None:
            require(type(slot) is int and slot >= 0 and file is line is column is None, "invalid slot query")
            answer["slot"] = slot
            row = self.slots.get((instance, slot))
            rows = [row] if row else []
        else:
            require(isinstance(file, str) and type(line) is int and line > 0 and
                    (column is None or type(column) is int and column > 0), "invalid address query")
            rows = self.addresses.get((instance, file, line, column), [])
            answer.update(file=file, line=line, column=column)
        answer["count"] = len(rows)
        if not rows:
            answer["status"] = "no_candidate"
        elif rows[0]["status"] != "matched":
            answer.update(status="unqualified", reason=rows[0]["status"])
        elif len({r["operation"] for r in rows}) != 1:
            answer["status"] = "ambiguous"
        else:
            first = rows[0]
            filename = self.files[first["location"][0]]
            answer.update(operation=first["operation"], file=filename, file_sha256=self.checksums[filename],
                          line=first["location"][1], status="unique" if len(rows) == 1 else "consensus")
            if len(rows) == 1:
                answer.update(column=first["location"][2], slot=first["slot"], token=first["token"])
        require(len(encode(answer)) <= MAX_REPLY, "operator response budget")
        return answer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("census", "operators", "sha256", "instance"):
        parser.add_argument(key)
    parser.add_argument("--file")
    for key in ("line", "column", "slot"):
        parser.add_argument("--"+key, type=int)
    args = parser.parse_args()
    inputs = []
    for path in (Path(args.census), Path(args.operators)):
        require(path.stat().st_size <= 32*1024*1024, "input budget")
        inputs.append(json.loads(path.read_bytes()))
    index = OperatorLookup(*inputs, args.sha256)
    print(encode(index.query(args.instance, file=args.file, line=args.line,
                             column=args.column, slot=args.slot)).decode())


if __name__ == "__main__":
    main()
