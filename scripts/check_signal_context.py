"""Reconcile name queries against native reports and replay MCP on both cores."""
import asyncio
from collections import Counter, defaultdict
from pathlib import Path
import subprocess
import sys

from rtlprep.census_query import file_sha
from rtlprep.native_delivery import MAX_BYTES, MAX_REPLY
from rtlprep.operator_lookup import encode
from rtlprep.raw_anchors import source_bytes
from rtlprep.signal_context import SignalContext, build
from scripts.check_local_writers import load


def audit(view, root, ports, crossings, delivery, chains, branches):
    writes = {(w["instance"], w["slot"]): w for w in delivery["items"]}
    links = {(r["instance"], r["slot"]): r for r in crossings["items"]}
    expectations = defaultdict(set)
    guard_map, sources = defaultdict(list), {}
    spans = {(p, r["slot"]): r["predicate"] for p, rows in branches["items"].items()
             for r in rows if "predicate" in r}
    for path, block in chains["items"].items():
        for i, j, side in block["guards"]:
            guard_map[path, i].append((j, side))
        for i, _, actual in block["disagreements"]:
            guard_map[path, i] = list(map(tuple, actual))

    checked, guarded, peak = set(), set(), 0
    for p in ports["items"]:
        address = p["instance"], p["slot"]
        if "signal" in p:
            expectations[p["signal"]].add(address)
        page = view.query(p["port"], "port", p["instance"], True)
        assert page["known"] == page["returned"] == 1 and page["status"] == "matched"
        row, = page["items"]
        assert all(row[k] == v for k, v in p.items())
        link = links[address]
        assert row["status"] == link["status"]
        peak = max(peak, len(encode(page)))
        for key, edge in (("writers", "source"), ("readers", "sink")):
            if key not in link:
                assert key not in row
                continue
            path = link[edge][0]
            assert row[key] == [[path, slot] for slot in link[key]]
            for slot in link[key]:
                site = path, slot
                checked.add(site)
                fact = page["facts"][path][str(slot)]
                assert all(fact[k] == v for k, v in writes[site].items())
                assert [(g["slot"], g["arm"]) for g in fact["guards"]] == guard_map[site]
                for g in fact["guards"]:
                    guarded.add(site)
                    assert g["span"] == spans[path, g["slot"]]
                    (i, start, _), (_, end, _) = g["span"]
                    name = delivery["files"][i]
                    if name not in sources:
                        sources[name] = source_bytes(root, name, delivery["checksums"][name]).decode().split("\n")
                    assert g["lines"] == sources[name][start-1:end]

    for name, addresses in expectations.items():
        seen = []
        offset = 0
        while offset is not None:
            page = view.query(name, offset=offset, limit=3)
            assert page["known"] == len(addresses) and page["returned"]
            seen.extend((r["instance"], r["slot"]) for r in page["items"])
            offset = page["next_offset"]
        assert len(seen) == len(addresses) and set(seen) == addresses
    assert len(links) == len(ports["items"]) and peak <= MAX_REPLY
    return dict(connections=len(links), names=len(expectations), sites=len(checked),
                guarded=len(guarded), peak_single_port_bytes=peak,
                states=dict(Counter(r["status"] for r in links.values())))


async def replay(path, view, queries):
    from mcp import Client, StdioServerParameters
    command = [sys.executable, "-m", "rtlprep.signal_context", str(path), file_sha(path)]
    params = StdioServerParameters(command=command[0], args=command[1:]+["--stdio"])
    async with Client(params) as client:
        for query in queries:
            response = await client.call_tool("rtl_signal_context", query)
            assert not response.is_error and response.structured_content == view.query(**query)
    name = queries[0]["name"]
    assert subprocess.check_output(command+["--name", name, "--detail"], timeout=15) == (
        encode(view.query(name, detail=True))+b"\n")


def check(cv32, cv64, reports, out):
    out.mkdir(parents=True)
    for stem, root, counts in (("cv32e40p", cv32, (782, 528, 22)),
                               ("cva6-rv64", cv64, (4108, 2268, 943))):
        name = stem+".json"
        data = [load(reports/("rq-native-"+k)/name)
                for k in ("ports", "crossings", "delivery", "chains", "branches", "scopes")]
        raw = encode(build(root, *data))
        assert len(raw) <= MAX_BYTES
        path = out/name
        path.write_bytes(raw)
        sha = file_sha(path)
        view = SignalContext(path, sha)
        summary = audit(view, root, *data[:-1])
        assert (summary["connections"], summary["names"], summary["states"]["excluded"]) == counts
        direct = next(r for r in data[0]["items"] if "signal" in r)
        refusal = next(r for r in data[0]["items"] if "refusal" in r)
        queries = [dict(name=direct["signal"], detail=True), dict(name="__absent_signal__"),
                   dict(name=refusal["port"], kind="port", instance=refusal["instance"])]
        if stem == "cva6-rv64":
            queries.extend([dict(name="halt_ctrl", detail=True),
                            dict(name="halt_i", kind="port", limit=1)])
            page = view.query("halt_ctrl", detail=True)
            assert {(r["instance"], r["port"], r["source"][1]) for r in page["items"]} == {
                ("cva6.commit_stage_i", "halt_i", 1161), ("cva6.i_frontend", "halt_i", 719),
                ("cva6.controller_i", "halt_o", 1410)}
            assert all(page["files"][str(r["source"][0])] == "core/cva6.sv" for r in page["items"])
            assert view.query("halt_i", "port")["status"] == "ambiguous"
            site, = page["facts"]["cva6.i_frontend"].values()
            assert site["lhs"] == ["npc_d"] and site["span"][0][1] == 406
            guard, = site["guards"]
            assert guard["arm"] == "yes" and guard["span"][0][1] == 405
            assert guard["lines"][0].strip() == "if (set_pc_commit_i) begin"
        asyncio.run(replay(path, view, queries))
        summary.update(snapshot_sha256=sha, mcp_queries=len(queries))
        (out/(stem+"-audit.json")).write_bytes(encode(summary))
        print(stem, summary)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
