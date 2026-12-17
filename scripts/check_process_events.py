"""Reconcile signal snapshots and independently read physical event headers."""
import asyncio
from collections import Counter
from functools import lru_cache
from pathlib import Path
import re
import sys

from rtlprep.census_query import file_sha
from rtlprep.native_delivery import MAX_BYTES, MAX_REPLY
from rtlprep.operator_lookup import encode
from rtlprep.process_events import build
from rtlprep.signal_context import SCHEMA, SignalContext
from scripts.check_signal_context import load, replay


def audit(root, data, report, view):
    counts = Counter()
    peak = 0
    controls = set()
    lines = {}

    @lru_cache(maxsize=128)
    def source(i):
        return (root/data["files"][i]).read_text().splitlines()

    for path, sites in data["facts"].items():
        parents = dict(report["relations"][path])
        records = {r["slot"]: r for r in report["items"].get(path, [])}
        for key, site in sites.items():
            timing = site["timing"]
            state = timing["status"]
            counts[state] += 1
            owner = parents[int(key)]
            assert timing.get("owner") == owner
            proc = records.get(owner, {})
            if "procedure" not in proc:
                assert state == ("no_process_receipt" if owner is None else "unresolved_process")
                continue
            assert timing["procedure"] == proc["procedure"] and timing["span"] == proc["span"]
            i, line, col = proc["span"][0]
            text = source(i)[line-1][col-1:]
            if state == "always_comb":
                assert re.match(r"always_comb\b", text)
            if site["operator"] != "<=":
                assert state != "edge_nba_if_reached"
                continue
            if proc["procedure"] == "AlwaysLatch":
                assert state == "other_process" and text.startswith("always_latch ")
                continue
            # Matched always and always_ff NBA owners on these cores have two simple edges.
            m = re.match(r"always(?:_ff)?\s*@\(\s*posedge\s+(\w+)\s*(?:,|\bor\b)\s*negedge\s+(\w+)\s*\)", text)
            assert m and state == "edge_nba_if_reached", (path, key, text, state)
            assert [e[:2] for e in timing["events"]] == [["posedge", m[1]], ["negedge", m[2]]]
            assert [e[2] for e in timing["events"]] == [
                slot for slot, p in parents.items() if p == owner and slot in records]
            controls.add((path, owner))
            lines[path, site["span"][0][1]] = site
    if "cva6.controller_i" in data["facts"]:
        for n, rhs in [(269, ["1", "'b", "0"]), (274, ["flush_dcache"])]:
            w = lines["cva6.controller_i", n]
            assert w["lhs"] == ["flush_dcache_o"] and w["rhs"] == rhs
            assert w["timing"]["span"][0][1] == 265
        npc, = [w for w in data["facts"]["cva6.i_frontend"].values() if w["span"][0][1] == 406]
        assert npc["lhs"] == ["npc_d"] and npc["timing"]["status"] == "always_comb"
    else:
        latch = data["facts"]["cv32e40p_core.sleep_unit_i.core_clock_gate_i"]["14"]
        assert latch["lhs"] == ["clk_en"] and latch["operator"] == "<="
        assert latch["timing"]["status"] == "other_process" and latch["timing"]["procedure"] == "AlwaysLatch"
        w = lines["cv32e40p_core.ex_stage_i", 459]
        assert w["lhs"] == ["regfile_we_lsu"] and w["rhs"] == ["regfile_we_i", "&", "~", "lsu_err_i"]
        assert w["timing"]["span"][0][1] == 452
    sample = None
    for row in data["items"]:
        query = dict(name=row["port"], kind="port", instance=row["instance"], detail=True)
        page = view.query(**query)
        assert page["items"] == [row] and page["page_status"] == "end"
        refs = row.get("writers", []) + row.get("readers", [])
        assert {(p, int(k)) for p, f in page["facts"].items() for k in f} == set(map(tuple, refs))
        for p, s in refs:
            fact = page["facts"][p][str(s)]
            assert fact == data["facts"][p][str(s)]
            if fact["timing"]["status"] == "edge_nba_if_reached" and sample is None:
                sample = query
        peak = max(peak, len(encode(page)))
    assert peak <= MAX_REPLY and sample
    return dict(states=dict(counts), edge_nba_owners=len(controls), peak_bytes=peak), sample


def run(cv32, cv64, snapshots, processes, out):
    out.mkdir(parents=True)
    for root, name, total in [(cv32, "cv32e40p", 231), (cv64, "cva6-rv64", 345)]:
        path = out/(name+".json")
        old, report = load(snapshots/path.name), load(processes/path.name)
        data = build(root, old, report)
        raw = encode(data)
        assert len(raw) <= MAX_BYTES
        path.write_bytes(raw)
        view = SignalContext(path, file_sha(path))
        summary, sample = audit(root, data, report, view)
        assert summary["states"]["edge_nba_if_reached"] == total
        asyncio.run(replay(path, view, [dict(name=next(r["signal"] for r in data["items"] if "signal" in r), detail=True),
                                      sample]))
        restored = view.data
        restored["schema"] = SCHEMA
        for sites in restored["facts"].values():
            for site in sites.values():
                del site["timing"]
        assert encode(restored) == (snapshots/path.name).read_bytes()
        summary.update(snapshot_sha256=file_sha(path), base_sha256=file_sha(snapshots/path.name))
        (out/(name+"-audit.json")).write_bytes(encode(summary))
        print(name, summary)


if __name__ == "__main__":
    run(*(Path(x) for x in sys.argv[1:]))
