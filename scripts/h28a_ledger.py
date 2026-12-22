"""One frozen public H28a campaign. No credentials, default transport or paid CLI."""
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from time import perf_counter_ns

from rtlprep.native_ledger import require
from scripts.h28_accounting import slots
from scripts.oracle_evidence_representation import parse_json
from scripts.rq3_api import journal
from scripts.rq3_responses import Tariff, decode, natural
from scripts.rq3_standard import Standard, compact


HOME = Path(__file__).resolve().parents[1]/"benchmarks/h28a"
PROTOCOL = "82a7858b0a37e4e460187ea51a39b5772ac57a40c466e956443d8b24a0d9401f"
MANIFEST = "d6fb29962e62269a5424e82fa47a1886f470d0a06e648080d2c28fa31643e118"
CAP = 2_000_000_000
MODEL = "gpt-6.1-terra"
RATE = Tariff("OpenAI standard short 2026-12-20", 1000, 50, 5000, 32768, 2048)


def sha(raw: bytes) -> str:
    return sha256(raw).hexdigest()


def maximum(item: dict) -> int:
    n = natural(item["input_tokens"], "preflight count")
    require(0 < n <= RATE.input_cap, "input ceiling")
    return n*RATE.input_rate + RATE.output_cap*RATE.output_rate


def protocol() -> dict:
    raw = (HOME/"protocol.json").read_bytes()
    require(sha(raw) == PROTOCOL, "protocol pin")
    plan = parse_json(raw)
    items = plan["items"]
    require(plan["model"] == MODEL and plan["tier"] == "default" and plan["effort"] == "medium"
            and plan["manifest_sha256"] == MANIFEST and plan["output_cap"] == RATE.output_cap
            and plan["input_nusd"] == RATE.input_rate and plan["output_nusd"] == RATE.output_rate,
            "model or pricing")
    require(len(items) == len({r["slot"] for r in items}) == len({r["request_sha256"] for r in items}) == 136
            and len({r["sha256"] for r in items}) == 66 and len({(r["sha256"], r["input_tokens"])
                                                               for r in items}) == 66, "trial grid")
    require(sum(r["input_tokens"] for r in items) == plan["input_tokens"]
            and sum(map(maximum, items)) == plan["reservation_nusd"] <= plan["api_cap_nusd"] == CAP,
            "total reservation")
    return plan


def prepare(root: Path) -> list[bytes]:
    plan = protocol()
    raw = (root/"manifest.json").read_bytes()
    require(sha(raw) == MANIFEST, "changed H28")
    provider = Standard(MODEL, simulated=True)
    bodies = []
    for (key, original), item in zip(slots(parse_json(raw), MANIFEST).items(), plan["items"], strict=True):
        require(key == item["slot"] and all(item[k] == v for k, v in original.items()), "trial drift")
        path = root/"messages"/(item["sha256"]+".txt")
        require(path.is_file() and not path.is_symlink(), "invalid prompt")
        msg = path.read_bytes()
        require(sha(msg) == item["sha256"], "message drift")
        data = parse_json(provider.prepare(msg.decode()))
        body = compact(dict(data, metadata={"h28_trial": key}))
        require(sha(body) == item["request_sha256"], "body drift")
        bodies.append(body)
    return bodies


def inspect(item: dict, raw: bytes) -> dict:
    """Fail closed on mismatched echoes, even for an otherwise valid repeated message."""
    obj = parse_json(raw)
    require(obj["object"] == "response" and obj["service_tier"] == "default"
            and obj["metadata"] == {"h28_trial": item["slot"]}, "response binding")
    require(obj["reasoning"]["effort"] == "medium" and obj["max_output_tokens"] == RATE.output_cap
            and obj["store"] is False and obj["tools"] == [] and obj["truncation"] == "disabled"
            and obj.get("previous_response_id") is None, "completion settings")
    result = decode(raw, MODEL, RATE)
    writes = obj["usage"]["input_tokens_details"].get("cache_write_tokens")
    require(result["cached_tokens"] == 0 and (writes is None or natural(writes, "cache writes") == 0),
            "unexpected caching")
    require(result["input_tokens"] == item["input_tokens"] and result["cost_nusd"] <= maximum(item),
            "usage drift")
    return result


def seal(item: dict, body: bytes, raw: bytes, elapsed: int) -> str:
    return sha(compact([item["slot"], sha(body), sha(raw), natural(elapsed, "latency")]))


def prefix(db, profile: dict, items: list, bodies: list) -> tuple[list, int]:
    (key, reserved), = db.execute("SELECT profile,reserved FROM campaign")
    require(key == compact(profile), "foreign campaign")
    rows = db.execute("SELECT pos,request,receipt,elapsed,seal FROM trials ORDER BY pos").fetchall()
    require(len(rows) == reserved <= len(items), "reservation drift")
    seen, costs = set(), 0
    for i, (pos, body, raw, elapsed, pin) in enumerate(rows):
        item = items[i]
        require(pos == i and body == bodies[i] and sha(body) == item["request_sha256"], "trial identity")
        require(raw is not None, "uncertain submission")
        require(pin == seal(item, body, raw, elapsed), "altered receipt")
        result = inspect(item, raw)
        require(result["response_id"] not in seen, "response replay")
        seen.add(result["response_id"])
        costs += result["cost_nusd"]
    return rows, costs


def run(root: Path, folder: Path, mode: str, *, send=None, limit=None, authorize_nusd=None,
        simulated: bool, progress=None) -> dict:
    """Commit first, send once, persist raw bytes before parsing. No retry or score feedback."""
    if limit is not None:
        natural(limit, "limit")
    require(type(simulated) is bool and (mode == "audit") == (send is None), "mode")
    if mode != "audit" and not simulated:
        require(natural(authorize_nusd, "authorization") == CAP, "wrong budget")
    items, bodies = protocol()["items"], prepare(root)
    profile = dict(plan=PROTOCOL, simulated=simulated, ceiling=CAP)
    remaining = [0]
    for item in reversed(items):
        remaining.append(remaining[-1]+maximum(item))
    sent = 0
    with closing(journal(folder, profile, mode)) as db:
        while True:
            with db:
                db.execute("BEGIN" if mode == "audit" else "BEGIN IMMEDIATE")
                rows, spent = prefix(db, profile, items, bodies)
                index = len(rows)
                bound = spent+remaining[len(items)-index]
                require(bound <= CAP, "budget exceeded")
                if mode == "audit" or index == len(items) or sent == limit:
                    return dict(received=index, spent_nusd=spent, upper_nusd=bound,
                                pending=len(items)-index, simulated=simulated)
                db.execute("INSERT INTO trials(pos,request) VALUES (?,?)", (index, bodies[index]))
                db.execute("UPDATE campaign SET reserved=reserved+1")
            start = perf_counter_ns()
            raw = send(bodies[index])
            elapsed = perf_counter_ns()-start
            require(type(raw) is bytes, "raw receipt required")
            with db:
                update = db.execute("UPDATE trials SET receipt=?,elapsed=?,seal=? WHERE pos=? AND receipt IS NULL",
                                    (raw, elapsed, seal(items[index], bodies[index], raw, elapsed), index))
                require(update.rowcount == 1, "reservation lost")
            sent += 1
            if progress is not None:
                progress(index+1, spent+inspect(items[index], raw)["cost_nusd"])
