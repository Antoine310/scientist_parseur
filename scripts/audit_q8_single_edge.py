"""Check the frozen Q7 control and every Q8 relay decision against source lines."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.offline_tokens import tokenizer
from scripts.audit_q7_transfer import audit


def check_decision(row):
    assert row["status"] == "local_paths" and row["target"] == "y"
    if row["instance"] == "relay.a":
        predicates = [["take"], ["clear"]]
        expected = {"00": [], "01": [4], "10": [3], "11": [3, 4]}
        rhs = {3: ["x"], 4: ["4", "'d", "0"]}
    else:
        assert row["instance"] == "relay.c"
        predicates = [["send"]]
        expected = {"0": [], "1": [17]}
        rhs = {17: ["x"]}
    writes = row["writes"]
    lines = {int(k): w["span"][0][1] for k, w in writes.items()}
    assert row["slot"] in lines and len(lines) == len(rhs)
    assert {lines[int(k)]: w["rhs"] for k, w in writes.items()} == rhs
    assert len(row["paths"]) == len(expected)
    assert len(row["tests"]) == len(predicates)
    for path in row["paths"]:
        assert [row["tests"][str(k)]["predicate"] for k, _ in path["arms"]] == predicates
        bits = "".join({"yes": "1", "no": "0"}[side] for _, side in path["arms"])
        sequence = expected.pop(bits)
        assert [lines[k] for k in path["ordered"]] == sequence
        assert path["last"] == (path["ordered"][-1] if sequence else None)
    assert not expected


def compare(base, out):
    frozen = (base/"manifest.json").read_bytes()
    assert sha256(frozen).hexdigest() == "7cd4ca7bf2cf7bb31c40756a0df1ddd64d8da084dabc0846ed5ee8aa967a4789"
    assert (base/"evaluation.json").read_bytes() == (out/"evaluation.json").read_bytes()
    before = json.loads(frozen)["families"]
    report = json.loads((out/"manifest.json").read_bytes())
    assert report["profile"] == "q8_single_edge_v1"
    assert report["families"]["delta"] == before["delta"]
    relay = report["families"]["relay"]
    for field in ("configuration_id", "population_sha256", "rtl_sha256"):
        assert relay[field] == before["relay"][field]
    for old, new in zip(before["relay"]["records"], relay["records"], strict=True):
        if old["arm"] in "FT":
            assert new == old
            continue
        assert old["event_gaps"] and not new["event_gaps"]
        for field in ("case", "arm", "features", "prompt_sha256"):
            assert new[field] == old[field]
        body = (out/"messages"/(new["message_sha256"]+".txt")).read_text().split("\n\n", 1)[1]
        bundle = json.loads(body)
        slots = {("relay.a", 14), ("relay.a", 16)}
        if new["features"]["stages"] == 3:
            slots.add(("relay.c", 12))
        decisions = bundle["decisions"]
        assert len(decisions) == len(slots)
        assert {(d["instance"], d["slot"]) for d in decisions} == slots
        for d in decisions:
            check_decision(d)
        for page in bundle["outputs"]:
            for name, sites in page["facts"].items():
                for site in sites.values():
                    if site["operator"] == "<=":
                        slots.remove((name, site["slot"]))
                        timing = site["timing"]
                        assert timing["status"] == "edge_nba_if_reached"
                        assert timing["events"] == [["posedge", "clk", 12 if name == "relay.a" else 10]]
        assert not slots


if __name__ == "__main__":
    base, out, ranks = map(Path, sys.argv[1:])
    audit(out, tokenizer(ranks), single_edge=True)
    compare(base, out)
