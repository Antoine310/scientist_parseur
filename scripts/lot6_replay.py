"""Offline instrumented replay. No candidate, private task, oracle or credentials."""
import asyncio
from collections import Counter
import json
from pathlib import Path
import sys
from time import perf_counter_ns

from rtlprep.ablation import LIMITS, Navigation, bodies, sha
from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from scripts.lot6_build import SEAL, build, protocol, timed
from scripts.lot6_sat import prove


def measure(message: str, enc, caps: list[int]) -> dict:
    tokens = len(enc.encode_ordinary(message))
    buf = message.encode()
    return dict(sha256=sha(buf), tokens=tokens, size=len(buf),
                fits=[limit for limit in caps if tokens <= limit])


def pack(question: str, turns: list) -> str:
    return question + "\n" + "\n".join(encode(item).decode() for item in turns)


async def compare(nav: Navigation, client, args: dict, costs: Counter) -> dict:
    start = perf_counter_ns()
    result = nav.read(**args)
    local = perf_counter_ns() - start
    require(local <= LIMITS["tool_seconds"] * 10**9, "local timeout")
    costs["direct"] += local
    start = perf_counter_ns()
    reply = await client.call_tool("rtl_lookup", args, read_timeout_seconds=LIMITS["tool_seconds"])
    costs["stdio"] += perf_counter_ns() - start
    require(not reply.is_error and len(reply.content) == 1
            and encode(result) == encode(reply.structured_content) == encode(json.loads(reply.content[0].text)),
            "MCP parity")
    require(result["status"] != "budget" and len(encode(result)) <= LIMITS["reply_bytes"], "reply limit")
    return dict(arguments=args, reply=result,
                sdk_bytes=len(encode(reply.model_dump(mode="json", by_alias=True, exclude_none=True))))


async def controls(nav, client, query):
    bad = [dict(query, owner="no.such.instance"), dict(query, port="absent"),
           dict(query, mode="unknown"), dict(query, ref="not-a-receipt")]
    for args in bad:
        try:
            nav.read(**args)
        except ValueError:
            pass
        else:
            raise ValueError("unrefused local control")
        r = await client.call_tool("rtl_lookup", args, read_timeout_seconds=LIMITS["tool_seconds"])
        require(r.is_error, "unrefused MCP control")
    return len(bad)


async def replay(snapshot, path, plan, texts, enc, costs):
    from mcp import Client, StdioServerParameters
    identity = sha(encode(snapshot))
    nav = timed(costs, "open_direct", Navigation.load, path, identity)
    params = StdioServerParameters(command=sys.executable,
                                   args=["-m", "scripts.lot6_mcp", str(path.resolve()), identity])
    rows = []
    order = plan["search"]
    query_costs = {mode: Counter() for mode in order}
    start = perf_counter_ns()
    async with Client(params) as client:
        costs["open_stdio"] = perf_counter_ns() - start
        for owner, block in nav.index.items():
            for port, pin in block["ports"].items():
                key = dict(owner=owner, port=port, direction=pin["direction"], file=block["file"])
                question = plan["prompt"] + "\n" + encode(key).decode()
                start = perf_counter_ns()
                static = {arm: measure(question + "\n" + text, enc, plan["static_inputs"])
                          for arm, text in texts.items()}
                costs["static_count"] += perf_counter_ns() - start
                search = {}
                offset = len(rows) % len(order)
                for mode in order[offset:] + order[:offset]:
                    args = dict(owner=owner, port=port, mode=mode)
                    first = await compare(nav, client, args, query_costs[mode])
                    turns = [first]
                    if first["reply"]["ref"]:
                        turns.append(await compare(nav, client, dict(args, ref=first["reply"]["ref"]),
                                                   query_costs[mode]))
                    require(len(turns) <= LIMITS["tool_calls"], "turn limit")
                    logical = [[t["arguments"], t["reply"]] for t in turns]
                    search[mode] = dict(turns=turns, **measure(pack(question, logical), enc,
                                                               plan["retrieval_inputs"]))
                rows.append(dict(query=key, static=static, search=search))
        refusals = await controls(nav, client, rows[0]["search"][order[0]]["turns"][0]["arguments"])
    costs["paired_calls"] = query_costs
    return dict(plan=SEAL, snapshot=identity, texts={a: sha(t.encode()) for a, t in texts.items()},
                refusals=refusals, rows=rows)


def run(reports, root, ranks, stem, out):
    plan = protocol()
    out.mkdir()
    costs = Counter()
    snapshot = build(reports, root, stem, costs)
    path = out / "snapshot.json"
    path.write_bytes(encode(snapshot))
    claim = plan["claims"][stem]
    proof = timed(costs, "proof_and_mutant", prove, stem, root, claim, out / "sat")
    (out / "proof.json").write_bytes(encode(proof))
    texts = timed(costs, "render_and_decode", bodies, snapshot, claim, proof)
    require(list(texts) == plan["static"], "condition drift")
    for mode, text in texts.items():
        (out / (mode + ".txt")).write_bytes(text.encode())
    result = asyncio.run(replay(snapshot, path, plan, texts, tokenizer(ranks), costs))
    (out / "replay.json").write_bytes(encode(result))
    (out / "timing_ns.json").write_bytes(encode(costs))
    print(stem, len(result["rows"]), sha(encode(result)))


if __name__ == "__main__":
    reports, root, ranks, stem, out = sys.argv[1:]
    run(Path(reports), Path(root), Path(ranks), stem, Path(out))
