"""Reconstruct the successful public 7F envelopes from 7B files, without MCP."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from rtlprep.native_ledger import require
from scripts.oracle_evidence_representation import parse_json


def compact(data) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def expected(folder: Path) -> dict:
    public = parse_json((folder/"A/questions.json").read_bytes())
    rtl = (folder/"A/pilot.sv").read_bytes()
    require(sha256(rtl).hexdigest() == public["source_sha256"], "source")
    index = parse_json((folder/"B/index.json").read_bytes())
    instruction = (Path(__file__).resolve().parents[1]/"docs/rq3-response.md").read_bytes().decode()
    data = {}
    for filename in ("delivery", "chains"):
        raw = (folder/"C"/(filename+".json")).read_bytes()
        doc = parse_json(raw)
        header = {k: doc[k] for k in ("checksums", "configuration_id", "population_sha256")}
        header.update(files={"0": "pilot.sv"}, snapshot_sha256=sha256(raw).hexdigest())
        if filename == "delivery":
            replies = [dict(header, items=doc["items"], total=6, offset=0, scope="syntax_only_no_execution")]
        else:
            group = doc["items"]["pilot"]
            ends = parse_json((folder/"C/tools.json").read_bytes())["ends"]
            for end in ends:
                triples = group["paths"][str(end["slot"])]
                require(len(triples) == 1 and len(triples[0]) == 3, "pilot chain")
                ids = {str(n) for n in triples[0]}
                guards = {k: g for k, g in group["guards"].items() if k in ids}
                predicates = {str(n): group["predicates"][str(n)] for g in guards.values() for n, _ in g}
                replies.append(dict(header, **end, status="present", paths=triples,
                                    writes=[group["writes"][k] for k in sorted(ids)],
                                    guards=guards, predicates=predicates,
                                    scope="local_two_edges_qualified_if_only_no_execution_or_priority"))
    require(len(replies) == 3, "reply count")
    for q in public["questions"]:
        obj = dict(instruction=instruction, rtl=rtl.decode(), question=q["question"])
        for c in "ABC":
            if c == "B":
                obj["index"] = index
            if c == "C":
                obj["mcp"] = replies
            data[q["id"], c] = (compact(obj), public["source_sha256"])
    return data


def audit(source: Path, output: Path, block: int) -> dict:
    orders = ("ABC", "ACB", "BAC", "BCA", "CAB", "CBA")
    require(0 <= block < len(orders), "block")
    order = orders[block]
    report = parse_json((output/"run.json").read_bytes())
    checksum = report.pop("sha256")
    require(sha256(compact(report)).hexdigest() == checksum, "run digest")
    meta = report["meta"]
    require(meta["block"] == block and meta["order"] == order and meta["inference"] is False,
            "block identity")
    journal = parse_json((output/"journal.json").read_bytes())
    rows = report["trials"]
    require(len(rows) == len(journal) == 48, "population")
    sizes = Counter()
    for i, variant in enumerate(("w4-0", "w4-1", "w8-0", "w8-1")):
        inputs = expected(source/variant)
        for j, q in enumerate("ABCD"):
            for k, arm in enumerate(order):
                pos = 12*i + 3*j + k
                payload, source_sha = inputs[q, arm]
                h = sha256(payload).hexdigest()
                trial = dict(variant=variant, condition=arm, question=q, source_sha256=source_sha,
                             status="response", raw=compact(dict(dry_run_sha256=h)).decode())
                row = rows[pos]
                require(trial == journal[pos] and trial.items() <= row.items(), "receipt")
                require(h == row["input_sha256"] and len(payload) == row["confirmed_bytes"]
                        == row["input_bytes"] <= meta["byte_limit"], "payload")
                sizes[arm] += len(payload)
    return dict(block=block, order=order, bytes=dict(sizes))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("conditions", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--block", type=int, required=True)
    args = parser.parse_args()
    print(json.dumps(audit(args.conditions, args.output, args.block)))
