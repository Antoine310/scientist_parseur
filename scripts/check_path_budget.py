"""Recount all valid calls and compare recovered paths with frozen full consultations."""
import asyncio
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

from rtlprep.census_query import file_sha
from rtlprep.compact_paths import expand
from rtlprep.offline_tokens import tokenizer, RANK_SHA
from rtlprep.operator_lookup import encode
from rtlprep.path_budget import PathBudget, rollout
from rtlprep.port_paths import PortPaths
from rtlprep.signal_context import SignalContext
from scripts.check_compact_paths import BASE

CAPS = (2048, 8192)


def cost(enc, obj):
    return len(enc.encode(encode(obj).decode(), disallowed_special=()))


def baseline(graph, enc, seed, digest):
    offset = 0
    calls, paths = [], []
    while offset is not None:
        assert offset == 7*len(calls)
        query = dict(seed, offset=offset, limit=7, conditions=True, presentation="auto")
        reply = graph.query(**query)
        page = expand(reply) if "format" in reply else reply
        assert not page["truncated"] and page["paths"] and page["page_status"] != "budget"
        raw = encode(page)
        digest.update(raw+b"\n")
        calls.append([cost(enc, query), cost(enc, reply), len(raw), cost(enc, page)])
        paths.extend(page["paths"])
        offset = page["next_offset"]
    return calls, paths


def trace(graph, enc, seed, cap, paths):
    session = PathBudget(graph, enc)
    request = dict(seed, tokens=cap)
    calls, recovered, spent = [], 0, 0
    for reply in rollout(session, request):
        a, b = cost(enc, {"request": request}), cost(enc, reply)
        spent += a+b
        assert spent <= cap
        stop = reply["stop"]
        n = 0
        if "page" in reply:
            value = reply["page"]
            page = expand(value) if "format" in value else value
            n = len(page["paths"])
            assert n and page["query"]["offset"] == recovered and not page["truncated"]
            assert page["paths"] == paths[recovered:recovered+n]
            assert page["enumerated"] == len(paths)
            assert encode(page) == encode(graph.query(**page["query"]))
            recovered += n
            assert page["next_offset"] == (recovered if recovered < len(paths) else None)
        else:
            assert reply == dict(stop="budget", offset=recovered)
        calls.append([a, b, n, stop])
        if stop == "more":
            assert n and recovered < len(paths)
            request = {"resume": reply["resume"]}
    assert (stop == "end") == (recovered == len(paths))
    assert stop in ("end", "budget")
    return calls, recovered


def minimal_arguments(enc, seed, full, calls, cap):
    """Post-hoc sensitivity only. Omit optional defaults on both interfaces."""
    identity = {k: seed[k] for k in ("name", "kind", "instance")}
    reference = 0
    for i, (_, response, _, _) in enumerate(full):
        q = dict(identity, conditions=True, presentation="auto", limit=7)
        if i:
            q["offset"] = 7*i
        reference += cost(enc, q)+response
    initial = cost(enc, {"request": dict(identity, tokens=cap)})
    progressive = initial+calls[0][1]+sum(a+b for a, b, _, _ in calls[1:])
    return reference, progressive


def measure(graph, enc, name):
    digest = sha256()
    base = Counter()
    groups = {str(c): Counter() for c in CAPS}
    samples = []
    sensitivity = {str(c): Counter() for c in CAPS}
    example = None
    for (instance, slot), row in sorted(graph.rows.items()):
        seed = dict(name=row["port"], kind="port", instance=instance, direction="downstream", depth=4)
        full, paths = baseline(graph, enc, seed, digest)
        standard = sum(a+b for a, b, _, _ in full)
        base.update(ports=1, excluded=int(row["status"] == "excluded"), calls=len(full), paths=len(paths)-1,
                    arguments=sum(r[0] for r in full), responses=sum(r[1] for r in full),
                    raw_bytes=sum(r[2] for r in full), raw_tokens=sum(r[3] for r in full))
        sample = [instance, slot, len(paths), full]
        for cap in CAPS:
            calls, n = trace(graph, enc, seed, cap, paths)
            if len(calls) > 1 and example is None:
                example = dict(seed, tokens=cap)
            sample.append(calls)
            stats = groups[str(cap)]
            args, replies = sum(r[0] for r in calls), sum(r[1] for r in calls)
            stats.update(calls=len(calls), arguments=args, responses=replies, paths=max(0, n-1),
                         exclusions_seen=int(row["status"] == "excluded" and n > 0),
                         refusals=int(calls[-1][2] == 0))
            if n == len(paths):
                assert len(full) == (n+6)//7
                x, y = minimal_arguments(enc, seed, full, calls, cap)
                alt = sensitivity[str(cap)]
                alt.update(baseline=x, progressive=y)
                alt["less" if y < x else "more" if y > x else "equal"] += 1
                stats.update(complete=1, baseline_complete=standard, progressive_complete=args+replies)
                stats["more" if args+replies > standard else "less" if args+replies < standard else "equal"] += 1
            else:
                stats["partial" if n else "empty"] += 1
        samples.append(sample)
    assert (base["calls"], base["raw_bytes"], base["raw_tokens"], digest.hexdigest()) == BASE[name]
    assert (base["ports"], base["paths"], base["responses"]) == (
        (782, 2193, 1225050) if name == "cv32e40p" else (4108, 4926, 4125945))
    expected = ((710, 1182, 67), (772, 1594, 10)) if name == "cv32e40p" else (
        (3896, 3507, 202), (4076, 4635, 32))
    for group, values in zip(groups.values(), expected, strict=True):
        assert (group["complete"], group["paths"], group["refusals"]) == values
        assert group["empty"] == 0 and group["exclusions_seen"] == base["excluded"]
    assert example
    return dict(baseline=base, budgets=groups, samples=samples, example=example, caps=CAPS,
                minimal_arguments_complete=sensitivity,
                baseline_sha256=digest.hexdigest(), tokenizer="tiktoken-0.12.0/cl100k_base",
                ranks_sha256=RANK_SHA, snapshot_sha256=graph.view.header["snapshot_sha256"])


async def replay(graph, enc, path, ranks, q):
    from mcp import Client, StdioServerParameters
    cmd = [sys.executable, "-m", "rtlprep.signal_context", str(path), file_sha(path), "--ranks", str(ranks)]
    args = ["--budget-paths", q["name"], "--instance", q["instance"], "--kind", "port", "--tokens", str(q["tokens"])]
    expected = list(rollout(PathBudget(graph, enc), q))
    assert len(expected) > 1
    assert subprocess.check_output(cmd+args, timeout=30) == b"".join(encode(r)+b"\n" for r in expected)
    params = StdioServerParameters(command=cmd[0], args=cmd[1:]+["--stdio"],
                                   env={"PYTHONPATH": os.environ.get("PYTHONPATH", "")})
    async with Client(params) as client:
        for item in expected:
            response = await client.call_tool("rtl_path_budget", dict(request=q))
            assert not response.is_error and encode(response.structured_content) == encode(item)
            if "resume" in item:
                q = dict(resume=item["resume"])


def check(snapshots, ranks, out):
    out.mkdir(parents=True)
    enc = tokenizer(ranks)
    for name in BASE:
        path = snapshots/(name+".json")
        graph = PortPaths(SignalContext(path, file_sha(path)))
        report = measure(graph, enc, name)
        print(name, json.dumps([report["baseline"], report["budgets"]]), flush=True)
        asyncio.run(replay(graph, enc, path, ranks, report["example"]))
        (out/path.name).write_bytes(encode(report))


if __name__ == "__main__":
    check(*(Path(x) for x in sys.argv[1:]))
