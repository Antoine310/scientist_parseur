"""Reconcile local path conditions against branch intervals and native owners."""
import asyncio
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import subprocess
import sys

from rtlprep.census_query import file_sha
from rtlprep.native_delivery import MAX_REPLY
from rtlprep.operator_lookup import encode
from rtlprep.port_paths import PortPaths
from rtlprep.signal_context import SignalContext
from scripts.check_signal_context import load


def audit(graph, branches, processes):
    data = graph.view.data
    assert all(r[k] == data[k] for r in (branches, processes)
               for k in ("configuration_id", "population_sha256"))
    owners = {p: dict(rows) for p, rows in processes["relations"].items()}

    def fact(site):
        return data["facts"][site[0]][str(site[1])]

    @lru_cache(maxsize=None)
    def arms(site):
        a, b = fact(site)["span"]
        result = {}
        for r in branches["items"].get(site[0], []):
            if r["status"] != "matched":
                continue
            for side in ("yes", "no"):
                if r.get(side) and r[side][0] <= a <= b <= r[side][1]:
                    result[r["slot"]] = side
        return result

    def conflicts(a, b):
        if a[0] != b[0]:
            return []
        owner = owners[a[0]][a[1]]
        if owner is None or owner != owners[b[0]][b[1]]:
            return []
        return sorted(k for k in arms(a).keys() & arms(b).keys() if arms(a)[k] != arms(b)[k])

    bridges = defaultdict(set)
    for i, row in graph.rows.items():
        for j, site in graph.forward.get(i, []):
            if site:
                bridges[i, j].add(site)
    variants, examples = set(), {}
    counts = defaultdict(Counter)
    for address, seed in graph.rows.items():
        offset = 0
        while offset is not None:
            args = dict(name=seed["port"], kind="port", instance=address[0], limit=7, offset=offset)
            page = graph.query(**args, conditions=True)
            plain = graph.query(**args)
            assert not page["truncated"] and len(encode(page)) <= MAX_REPLY
            assert page["next_offset"] == plain["next_offset"]
            for item, original in zip(page["paths"], plain["paths"], strict=True):
                c = item.pop("conditions")
                assert item == original and c["feasible"] == "unknown"
                n = len(item["ports"])
                nodes = list(map(tuple, item["ports"]))
                sites = {i: tuple(s) for i, s in enumerate(item["via"]) if s}
                assert len(c["steps"]) == n-1
                nba, guarded, refused = [], False, False
                for i, step in enumerate(c["steps"]):
                    if i not in sites:
                        assert step == dict(kind="shared_symbol")
                        continue
                    s = sites[i]
                    w = fact(s)
                    assert step["kind"] == "assignment" and step["timing"] == w["timing"]["status"]
                    assert owners[s[0]][s[1]] == w["timing"].get("owner")
                    assert step["guard_status"] == w["guard_status"] == "if_view_only"
                    assert sorted(map(tuple, step["arms"])) == sorted(arms(s).items()), (s, step, arms(s))
                    guarded |= bool(arms(s))
                    pair = nodes[i], nodes[i+1]
                    alternatives = {alt: conflicts(s, alt) for alt in bridges[pair] if conflicts(s, alt)}
                    assert {tuple(a["site"]): a["opposite_if"] for a in step["alternatives"]} == alternatives
                    for a in step["alternatives"]:
                        alt = tuple(a["site"])
                        assert a["span"] == fact(alt)["span"]
                        variants.add((pair, tuple(sorted((s, alt)))))
                        line = w["span"][0][1]
                        if (line, a["span"][0][1]) in ((111, 123), (356, 360)):
                            r = next(r for r in branches["items"][s[0]] if r["slot"] in a["opposite_if"])
                            if r["span"][0][1] == {111: 104, 356: 355}[line]:
                                assert data["files"][w["span"][0][0]] == {
                                    111: "rtl/cv32e40p_aligner.sv", 356: "core/commit_stage.sv"}[line]
                                assert w["lhs"] == fact(alt)["lhs"] == [
                                    "instr_aligned_o" if line == 111 else "csr_wdata_o"]
                                assert arms(s)[r["slot"]] == "yes" and arms(alt)[r["slot"]] == "no"
                                examples["opposite"] = args
                    if w["timing"]["status"] == "edge_nba_if_reached":
                        nba.append(i)
                        rule = data["decisions"][s[0]][str(s[1])]
                        if rule["status"] == "refused":
                            refused = True
                            assert step["decision"] == rule
                        else:
                            decision = step["decision"]
                            assert decision["reached"] == [j for j, r in enumerate(rule["paths"]) if s[1] in r["ordered"]]
                            assert decision["last"] == [j for j, r in enumerate(rule["paths"]) if r["last"] == s[1]]
                assert c["conditional_nba_steps"] == nba
                assert c["opposite_on_path"] == [dict(steps=[i, j], opposite_if=conflicts(a, b))
                    for (i, a), (j, b) in combinations(sites.items(), 2) if conflicts(a, b)]
                if n > 1:
                    counts[n].update(paths=1, guarded=int(guarded), nba=int(bool(nba)),
                                     multiple=int(len(nba) > 1), refused=int(refused),
                                     opposite=int(bool(c["opposite_on_path"])))
                if nba == [0, 2]:
                    ws = [fact(sites[j]) for j in nba]
                    lines = [w["span"][0][1] for w in ws]
                    if lines in ([246, 1595], [766, 639]):
                        assert [w["timing"]["events"][0][1] for w in ws] == (
                            ["clk", "clk"] if lines[0] == 246 else ["ex1_pipe_clk", "ex2_pipe_clk"])
                        guards = ["if_valid && instr_valid", "id_valid_o"] if lines[0] == 246 else [
                            "ex1_pipedown", "ex2_pipedown"]
                        for w, text in zip(ws, guards):
                            assert any(text in g["lines"][0] and g["arm"] == "yes" for g in w["guards"])
                        names = [Path(data["files"][w["span"][0][0]]).name for w in ws]
                        assert names == (["cv32e40p_if_stage.sv", "cv32e40p_id_stage.sv"] if lines[0] == 246
                                         else ["ct_vfdsu_prepare.v", "ct_vfdsu_srt.v"])
                        assert item["via"][1] is None
                        examples["two_nba"] = args
                        end = graph.rows[nodes[-1]]
                        reverse = dict(name=end["port"], kind="port", instance=end["instance"],
                                       direction="upstream", limit=7, offset=0)
                        while True:
                            back = graph.query(**reverse, conditions=True)
                            if any(x["ports"] == item["ports"] and x["via"] == item["via"] and
                                   x["conditions"] == c for x in back["paths"]):
                                break
                            assert back["next_offset"] is not None
                            reverse["offset"] = back["next_offset"]
                        examples["reverse"] = reverse
            offset = page["next_offset"]
    assert set(examples) == {"opposite", "two_nba", "reverse"}
    return dict(counts={str(k): dict(v) for k, v in counts.items()}, alternatives=len(variants)), examples


async def replay(path, graph, examples):
    from mcp import Client, StdioServerParameters
    cmd = [sys.executable, "-m", "rtlprep.signal_context", str(path), file_sha(path)]
    q = examples["two_nba"]
    cli = cmd+["--paths", q["name"], "--kind", "port", "--instance", q["instance"], "--conditions",
               "--offset", str(q["offset"]), "--limit", str(q["limit"])]
    assert subprocess.check_output(cli, timeout=20) == encode(graph.query(**q, conditions=True))+b"\n"
    async with Client(StdioServerParameters(command=cmd[0], args=cmd[1:]+["--stdio"])) as client:
        for args in examples.values():
            result = await client.call_tool("rtl_port_paths", dict(args, conditions=True))
            assert not result.is_error and result.structured_content == graph.query(**args, conditions=True)


def run(snapshots, branches, processes, out):
    out.mkdir(parents=True)
    for name in ("cv32e40p.json", "cva6-rv64.json"):
        path = snapshots/name
        graph = PortPaths(SignalContext(path, file_sha(path)))
        summary, examples = audit(graph, load(branches/name), load(processes/name))
        expected = ([(693, 148, 49, 0), (617, 275, 121, 0), (883, 674, 171, 2)], 29) if name == "cv32e40p.json" else (
            [(2191, 142, 46, 0), (1615, 255, 83, 0), (1120, 271, 69, 12)], 36)
        assert summary["alternatives"] == expected[1]
        for n, values in enumerate(expected[0], 2):
            assert summary["counts"][str(n)] == dict(zip(
                ("paths", "guarded", "nba", "multiple", "refused", "opposite"), (*values, 0, 0)))
        print(name, summary)
        asyncio.run(replay(path, graph, examples))
        summary.update(snapshot_sha256=file_sha(path),
                       examples={k: graph.query(**q, conditions=True) for k, q in examples.items()})
        (out/name).write_bytes(encode(summary))


if __name__ == "__main__":
    run(*(Path(x) for x in sys.argv[1:]))
