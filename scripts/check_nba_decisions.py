"""Cross-check projected paths against source intervals from native branch receipts."""
import asyncio
from collections import Counter
from itertools import product
from pathlib import Path
import subprocess
import sys

from rtlprep.census_query import file_sha
from rtlprep.nba_decisions import build
from rtlprep.native_delivery import MAX_BYTES, MAX_REPLY
from rtlprep.operator_lookup import encode
from rtlprep.signal_context import SignalContext, TIMED
from scripts.check_signal_context import load


def audit_group(rule, owner, branches):
    start, end = owner["span"]
    locations = {tuple(t["at"]): int(k) for k, t in rule["tests"].items()}
    assert len(locations) == len(rule["tests"]) <= 12
    expected = {}
    for key, w in rule["writes"].items():
        a, b = w["span"]
        required = {}
        for branch in branches:
            if branch["status"] != "matched":
                continue
            x, y = branch["span"]
            if not start <= x <= a <= b <= y <= end:
                continue
            side, = [s for s in ("yes", "no") if branch.get(s)
                     and branch[s][0] <= a <= b <= branch[s][1]]
            required[locations[tuple(x)]] = side
        expected[int(key)] = required
    assert set(locations.values()) == {i for req in expected.values() for i in req}
    order = sorted(expected, key=lambda i: rule["writes"][str(i)]["span"])
    seen = set()
    for values in product(("yes", "no"), repeat=len(locations)):
        mask = dict(zip(locations.values(), values))
        active = [i for i in order if expected[i].items() <= mask.items()]
        j, = [n for n, row in enumerate(rule["paths"]) if all(mask[k] == v for k, v in row["arms"])]
        seen.add(j)
        route = rule["paths"][j]
        assert route["ordered"] == active and route["last"] == (active[-1] if active else None)
    assert len(seen) == len(rule["paths"])
    return 2**len(locations)


async def replay(path, view, query):
    from mcp import Client, StdioServerParameters
    cmd = [sys.executable, "-m", "rtlprep.signal_context", str(path), file_sha(path)]
    assert subprocess.check_output(cmd+["--instance", query["instance"], "--slot", str(query["slot"])],
                                   timeout=15) == encode(view.decision(**query))+b"\n"
    async with Client(StdioServerParameters(command=cmd[0], args=cmd[1:]+["--stdio"])) as client:
        for q in (query, dict(instance="missing", slot=0)):
            r = await client.call_tool("rtl_nba_decision", q)
            assert not r.is_error and r.structured_content == view.decision(**q)


def run(cv32, cv64, snapshots, processes, reports, out):
    out.mkdir(parents=True)
    for root, name, total in [(cv32, "cv32e40p", 231), (cv64, "cva6-rv64", 345)]:
        path = out/(name+".json")
        old, report = load(snapshots/path.name), load(processes/path.name)
        delivery, branches = [load(reports/("rq-native-"+k)/path.name) for k in ("delivery", "branches")]
        assert all(branches[k] == old[k] for k in ("configuration_id", "population_sha256"))
        data = build(root, old, report, delivery)
        raw = encode(data)
        assert len(raw) <= MAX_BYTES
        path.write_bytes(raw)
        view = SignalContext(path, file_sha(path))
        keys = {(p, k) for p, f in old["facts"].items() for k, w in f.items()
                if w["timing"]["status"] == "edge_nba_if_reached"}
        assert len(keys) == total and keys == {(p, k) for p, f in data["decisions"].items() for k in f}
        counts = Counter()
        groups = {}
        for p, k in sorted(keys):
            r = view.decision(p, int(k))
            assert len(encode(r)) <= MAX_REPLY and r["status"] in ("local_paths", "refused")
            counts[r.get("reason", r["status"])] += 1
            if r["status"] == "refused":
                continue
            key = p, r["timing"]["owner"], r["target"]
            rule = data["decisions"][p][k]
            assert groups.setdefault(key, rule) == rule
        checks = empty = priority = extra = 0
        for (p, owner, target), rule in groups.items():
            proc, = [r for r in report["items"][p] if r["slot"] == owner]
            checks += audit_group(rule, proc, branches["items"].get(p, []))
            extra += len(set(rule["writes"])-set(old["facts"][p]))
            sequences = {tuple(rule["writes"][str(i)]["span"][0][1] for i in route["ordered"])
                         for route in rule["paths"]}
            empty += () in sequences
            priority += any(len(s) > 1 for s in sequences)
            if target == "regfile_we_lsu":
                assert sequences == {(455,), (459,), (466,), ()}
            if target == "mult_operator_ex_o":
                assert (1536, 1545) in sequences
            if target == "flush_dcache_o":
                assert sequences == {(269,), (274,)}
        expected = (168, 79, 2082, 64, 1, 15) if root == cv32 else (260, 100, 412, 18, 0, 11)
        assert (counts["local_paths"], len(groups), checks, empty, priority, extra) == expected
        assert counts["partial_target"] == total-expected[0]
        targets = {key[2] for key in groups}
        assert ({"regfile_we_lsu", "mult_operator_ex_o"} if root == cv32 else {"flush_dcache_o"}) <= targets
        p, k = next((p, k) for p, k in sorted(keys) if data["decisions"][p][k].get("target")
                    in ("regfile_we_lsu", "flush_dcache_o"))
        asyncio.run(replay(path, view, dict(instance=p, slot=int(k))))
        restored = view.data
        del restored["decisions"]
        restored["schema"] = TIMED
        assert encode(restored) == (snapshots/path.name).read_bytes()
        summary = dict(states=dict(counts), groups=len(groups), masks=checks, with_no_write=empty,
                       with_ordered_writes=priority, additional_sites=extra, snapshot_sha256=file_sha(path))
        (out/(name+"-audit.json")).write_bytes(encode(summary))
        print(name, summary)


if __name__ == "__main__":
    run(*(Path(x) for x in sys.argv[1:]))
