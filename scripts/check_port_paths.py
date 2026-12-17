"""Reconcile directed queries against native two-port pairs and source oracles."""
import asyncio
from collections import defaultdict
from pathlib import Path
import subprocess
import sys

from rtlprep.census_query import file_sha
from rtlprep.completeness_reference import digest
from rtlprep.native_delivery import MAX_REPLY
from rtlprep.operator_lookup import encode
from rtlprep.port_paths import PortPaths
from rtlprep.signal_context import SignalContext
from scripts.check_signal_context import load


def audit(graph, crossings, pairs):
    assert digest(crossings) == pairs["crossings_sha256"]
    assert all(r[k] == graph.view.header[k] for r in (crossings, pairs)
               for k in ("configuration_id", "population_sha256"))
    ports = crossings["items"]
    keys = [(p["instance"], p["slot"]) for p in ports]
    assert len(set(keys)) == len(keys) and set(keys) == graph.rows.keys()
    edges = defaultdict(list)
    for pair in pairs["items"]:
        i, j, s = pair["first"], pair["second"], pair["via"]
        via = None if s is None else (ports[i]["sink"][0], s)
        edges[keys[i]].append((keys[j], via))
    # Global relational composition. Reverse queries must recover exactly the same tuples.
    layer = [((k,), ()) for k in keys]
    counts, bridged = [], []
    expected = defaultdict(set)
    for depth in range(1, 5):
        counts.append(len(layer))
        bridged.append(sum(any(s is not None for s in sites) for _, sites in layer))
        for nodes, sites in layer:
            expected["upstream", nodes[-1]].add((nodes, sites))
            expected["downstream", nodes[0]].add((nodes, sites))
        if depth < 4:
            layer = [(nodes+(n,), sites+(s,)) for nodes, sites in layer
                     for n, s in edges[nodes[-1]] if n not in nodes]
    peak = 0
    for (direction, seed), want in expected.items():
        seen = set()
        offset = 0
        while offset is not None:
            page = graph.query(graph.rows[seed]["port"], "port", seed[0], direction, 4, offset, 7)
            assert page["status"] == "matched" and not page["truncated"]
            assert page["enumerated"] == len(want) and page["paths"]
            peak = max(peak, len(encode(page)))
            assert peak <= MAX_REPLY
            addresses = {(r["instance"], r["slot"]) for r in page["ports"]}
            assert addresses == {tuple(k) for path in page["paths"] for k in path["ports"]}
            for item in page["paths"]:
                nodes = tuple(map(tuple, item["ports"]))
                sites = tuple(tuple(s) if s else None for s in item["via"])
                assert (nodes, sites) not in seen
                seen.add((nodes, sites))
                for site in sites:
                    if site:
                        p, slot = site
                        assert page["facts"][p][str(slot)] == graph.view.data["facts"][p][str(slot)]
            offset = page["next_offset"]
        assert seen == want
    return counts, bridged, peak


def oracle(graph, cv32):
    cases = [("fs_off_o", "cv32e40p_core.cs_registers_i", [980, 618, 1051]),
             ("csr_rdata_o", "cv32e40p_core.cs_registers_i", [978, 840, 864])] if cv32 else [
                 ("commit_ack_o", "cva6.commit_stage_i", [1168, 973, 221])]
    queries = []
    for name, instance, lines in cases:
        query = dict(name=name, kind="port", instance=instance, depth=3, limit=50)
        page = graph.query(**query)
        assert page["next_offset"] is None
        match, = [item for item in page["paths"] if
                  [graph.rows[tuple(n)]["source"][1] for n in item["ports"]] == lines]
        rows = [graph.rows[tuple(n)] for n in match["ports"]]
        files = [page["files"][str(r["source"][0])] for r in rows]
        if name == "csr_rdata_o":
            assert files == ["rtl/cv32e40p_core.sv"]*3 and match["via"][0] is None
            p, slot = match["via"][1]
            w = page["facts"][p][str(slot)]
            assert page["files"][str(w["span"][0][0])] == "rtl/cv32e40p_ex_stage.sv"
            assert w["span"][0][1] == 222 and w["rhs"] == ["csr_rdata_i"]
            assert w["lhs"] == ["regfile_alu_wdata_fw_o"]
            assert any("csr_access_i" in g["lines"][0] and g["arm"] == "yes" for g in w["guards"])
        else:
            assert match["via"] == [None, None]
            assert files == (["rtl/cv32e40p_core.sv"]*2+["rtl/cv32e40p_id_stage.sv"] if cv32 else
                             ["core/cva6.sv"]*2+["core/issue_stage.sv"])
            assert rows[-1]["instance"].endswith(".decoder_i" if cv32 else ".i_scoreboard")
            if not cv32:
                assert all(r["source"][1] != 1229 for r in page["ports"])
        queries.extend([query, dict(name=rows[-1]["port"], instance=rows[-1]["instance"],
                                    kind="port", direction="upstream", limit=2)])
    return queries


async def replay(path, graph, queries):
    from mcp import Client, StdioServerParameters
    cmd = [sys.executable, "-m", "rtlprep.signal_context", str(path), file_sha(path)]
    q = queries[0]
    cli = cmd+["--paths", q["name"], "--kind", "port", "--instance", q["instance"], "--depth", "3",
               "--limit", "50"]
    assert subprocess.check_output(cli, timeout=20) == encode(graph.query(**q))+b"\n"
    async with Client(StdioServerParameters(command=cmd[0], args=cmd[1:]+["--stdio"])) as client:
        for q in queries:
            result = await client.call_tool("rtl_port_paths", q)
            assert not result.is_error and result.structured_content == graph.query(**q)


def run(snapshots, reports, out):
    out.mkdir(parents=True)
    for name, expected in [("cv32e40p", [782, 693, 617, 883]), ("cva6-rv64", [4108, 2191, 1615, 1120])]:
        path = snapshots/(name+".json")
        graph = PortPaths(SignalContext(path, file_sha(path)))
        counts, bridged, peak = audit(graph, *(load(reports/("rq-native-"+k)/path.name) for k in ("crossings", "twoports")))
        assert counts == expected
        queries = oracle(graph, name == "cv32e40p")
        asyncio.run(replay(path, graph, queries))
        summary = dict(snapshot_sha256=file_sha(path), counts=counts, via_assignment=bridged, peak_bytes=peak,
                       mcp_queries=len(queries), examples=[graph.query(**q) for q in queries])
        (out/path.name).write_bytes(encode(summary))
        print(name, counts, bridged, peak)


if __name__ == "__main__":
    run(*(Path(x) for x in sys.argv[1:]))
