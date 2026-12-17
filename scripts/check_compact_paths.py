"""Offline paired response costs with frozen #443 byte and token baselines."""
import asyncio
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from rtlprep.census_query import file_sha
from rtlprep.compact_paths import compact, expand
from rtlprep.native_delivery import MAX_REPLY
from rtlprep.operator_lookup import encode
from rtlprep.port_paths import PortPaths
from rtlprep.signal_context import SignalContext
from scripts.check_rq_native_cost import tokenizer, RANK_SHA

BASE = {
    "cv32e40p": (950, 4727155, 1479765, "028299adff0855490ae502ef62de6989e11209ff30a4d7158b3559ebb800f93c"),
    "cva6-rv64": (4359, 17663628, 5429948, "c2781f4e77571e556d227ad80b7d2090d3c503ab91559d1332b867232b16ef76"),
}


def audit_tables(raw, table):
    """Check positional associations directly, without invoking the decoder."""
    names = table["instances"]
    assert len(set(names)) == len(names)
    assert {k: [name, raw["checksums"][name]] for k, name in raw["files"].items()} == table["files"]
    assert len(table["facts"]) == sum(map(len, raw["facts"].values()))
    for w in table["facts"]:
        p = names[w["instance"]]
        assert dict(w, instance=p) == raw["facts"][p][str(w["slot"])]
    for orig, row in zip(raw["ports"], table["ports"], strict=True):
        assert names[row["instance"]] == orig["instance"] and names[row["parent"]] == orig["parent"]
        for field in ("consumer_symbol", "producer_symbol"):
            if field in orig:
                i, j = row[field]
                assert [names[i], j] == orig[field]
    for orig, row in zip(raw["paths"], table["paths"], strict=True):
        ports = [table["ports"][i] for i in row["ports"]]
        assert [[names[p["instance"]], p["slot"]] for p in ports] == orig["ports"]
        for i, site, expected in zip(row["links"], orig["via"], orig["conditions"]["steps"], strict=True):
            via, step = table["links"][i]
            assert (None if via is None else [names[via[0]], via[1]]) == site
            assert step["kind"] == expected["kind"]
            for a, b in zip(step.get("alternatives", []), expected.get("alternatives", []), strict=True):
                assert [names[a["site"][0]], a["site"][1]] == b["site"]


async def replay(path, graph, examples):
    from mcp import Client, StdioServerParameters
    cmd = [sys.executable, "-m", "rtlprep.signal_context", str(path), file_sha(path)]
    q = examples["compact"]
    args = ["--paths", q["name"], "--kind", "port", "--instance", q["instance"], "--conditions",
            "--offset", str(q["offset"]), "--limit", "7", "--presentation", "compact"]
    assert subprocess.check_output(cmd+args, timeout=20) == encode(graph.query(**q, presentation="compact"))+b"\n"
    async with Client(StdioServerParameters(command=cmd[0], args=cmd[1:]+["--stdio"])) as client:
        for mode, query in examples.items():
            r = await client.call_tool("rtl_port_paths", dict(query, presentation=mode))
            assert not r.is_error and encode(r.structured_content) == encode(graph.query(**query, presentation=mode))


def measure(graph, enc):
    samples, examples, baseline = [], {}, sha256()
    groups = {k: Counter() for k in ("all", "seed_only", "multi_port")}
    for address, row in sorted(graph.rows.items()):
        offset = 0
        while offset is not None:
            query = dict(name=row["port"], kind="port", instance=address[0], offset=offset, limit=7, conditions=True)
            page = graph.query(**query)
            assert not page["truncated"] and page["paths"] and page["page_status"] != "budget"
            raw = encode(page)
            baseline.update(raw+b"\n")
            packed = encode(compact(page))
            assert len(packed) <= MAX_REPLY
            wire = json.loads(packed)
            audit_tables(page, wire)
            assert encode(expand(wire)) == raw
            auto = packed if len(packed) < len(raw) else raw
            assert encode(graph.query(**query, presentation="auto")) == auto
            group = "multi_port" if any(len(x["ports"]) > 1 for x in page["paths"]) else "seed_only"
            if group == "multi_port" and auto == packed:
                examples.setdefault("compact", query)
            if group == "seed_only":
                examples.setdefault("auto", query)
            tokens = [len(enc.encode_ordinary(s.decode("ascii"))) for s in (raw, packed)]
            stats = dict(pages=1, standard_bytes=len(raw), standard_tokens=tokens[0])
            for mode, s, t in (("compact", packed, tokens[1]), ("auto", auto, tokens[int(auto == packed)])):
                stats[mode+"_bytes"] = len(s)
                stats[mode+"_tokens"] = t
                sign = "less" if t < tokens[0] else "more" if t > tokens[0] else "equal"
                stats[mode+"_"+sign] = 1
            groups["all"].update(stats)
            groups[group].update(stats)
            samples.append([*address, offset, group, len(raw), len(packed), *tokens, auto == packed])
            offset = page["next_offset"]
    return dict(groups=groups, samples=samples, baseline_sha256=baseline.hexdigest()), examples


def check(snapshots, ranks, out):
    out.mkdir(parents=True)
    enc = tokenizer(ranks)
    for name, reference in BASE.items():
        path = snapshots/(name+".json")
        graph = PortPaths(SignalContext(path, file_sha(path)))
        result, examples = measure(graph, enc)
        info = result["groups"]["all"]
        assert (info["pages"], info["standard_bytes"], info["standard_tokens"], result["baseline_sha256"]) == reference
        assert set(examples) == {"compact", "auto"}
        asyncio.run(replay(path, graph, examples))
        result.update(tokenizer="tiktoken-0.12.0/cl100k_base", ranks_sha256=RANK_SHA,
                      snapshot_sha256=file_sha(path), examples=examples,
                      columns="instance slot offset group standard_bytes compact_bytes standard_tokens compact_tokens auto_packed".split())
        (out/path.name).write_bytes(encode(result))
        print(name, dict(info))


if __name__ == "__main__":
    check(*(Path(x) for x in sys.argv[1:]))
