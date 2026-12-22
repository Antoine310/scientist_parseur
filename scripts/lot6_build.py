"""Build the common artifact from authenticated reports, not the lot 5 answer lists."""
import json
from pathlib import Path
from time import perf_counter_ns

from rtlprep.ablation import LIMITS, sha
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from rtlprep.port_reader import parse
from rtlprep.raw_anchors import source_bytes
from scripts.lot3_hybrid import inputs
from scripts.lot5_search import collect

PLAN = Path(__file__).resolve().parents[1] / "benchmarks/lot6/protocol.json"
SEAL = "74b852b68ad076a062b67774a23ccc13616e146ba964c1afff8030351fb96daf"


def protocol(path: Path = PLAN) -> dict:
    raw = path.read_bytes()
    require(sha(raw) == SEAL, "protocol drift")
    plan = json.loads(raw)
    require(plan["limits"] == LIMITS and plan["api_calls"] == plan["spend_nusd"] == 0,
            "offline controls")
    return plan


def timed(costs, name, fn, *args):
    start = perf_counter_ns()
    result = fn(*args)
    costs[name] = perf_counter_ns() - start
    return result


def build(reports: Path, root: Path, stem: str, costs: dict) -> dict:
    profile = protocol()["profiles"][stem]
    data = timed(costs, "reports", inputs, reports, stem)
    c = data["native-census"]
    require(c["configuration_id"] == profile["configuration"]
            and c["population_sha256"] == profile["population"], "foreign census")
    ids = set(profile["instances"])
    start = perf_counter_ns()
    hashes = {p: c["configuration"]["files"][p] for p in profile["files"]}
    sources = {p: source_bytes(root, p, h).decode() for p, h in hashes.items()}
    scope = dict(configuration=c["configuration_id"], population=c["population_sha256"], files=hashes)
    costs["sources"] = perf_counter_ns() - start
    indices, files = timed(costs, "elaboration_and_index", collect, root.resolve(), c, ids)
    start = perf_counter_ns()
    ports = {(p["instance"], p["port"]): p for p in data["nba-decisions"]["items"]
             if p["instance"] in ids}
    delivery = {(p["instance"], p["slot"]): p for p in data["native-delivery"]["items"]
                if p["instance"] in ids and p["family"] == "assignment"}
    instances, rows, symbols = {}, [], set()
    syntax = {}
    for owner in sorted(ids):
        index, declarations, sites = indices[owner], {}, {}
        if files[owner] not in syntax:
            source = index.source
            syntax[files[owner]] = dict(words={k: sorted(v) for k, v in source.words.items()},
                statements=[[*pos, st.target, sorted(st.reads)] for pos, st in sorted(source.statements.items())])
        for port, (direction, symbol) in sorted(index.ports.items()):
            record = ports.pop((owner, port))
            binding = index.pins[port]
            file, line, col = binding["pin"]
            path = c["files"][file]
            require(path in sources and files[owner] in sources and record["direction"] == direction
                    and record.get("signal") == binding["actual"], "pin mismatch")
            actual = binding["actual"]
            symbols.add(symbol)
            if actual:
                symbols.add(actual)
            declarations[port] = dict(slot=record["slot"], symbol=symbol, direction=direction,
                                      pin=[path, line, col], refusal=record.get("refusal"))
            src, dst = (actual, symbol) if direction == "In" else (symbol, actual)
            rows.append(dict(kind="binding" if actual else "excluded", instance=owner,
                             slot=record["slot"], reads=[src] if actual else [], target=dst if actual else None))
        native = c["instances"][owner]["sites"]
        for e in index.edges:
            kind, role, at = native[e.slot]
            require([kind, role] == ["assignment", "body"] and c["files"][at[0]] == files[owner]
                    and tuple(at[1:]) == e.at, "active anchor")
            symbols.update([e.target, *e.reads])
            sites[str(e.slot)] = dict(at=at[1:], refusal=delivery[owner, e.slot].get("reason"))
            rows.append(dict(kind="nba" if e.nba else "blocking", instance=owner, slot=e.slot,
                             reads=list(e.reads), target=e.target))
        instances[owner] = dict(file=files[owner], sites=sites, ports=declarations)
    require(not ports and len(rows) == profile["ports"] + profile["assignments"]
            and len({(e["instance"], e["slot"]) for e in rows}) == len(rows)
            and sum(e["kind"] == "excluded" for e in rows) == profile["excluded"], "population")
    index = dict(instances=instances, symbols=sorted(symbols))
    relations = dict(schema="structural_relations/1", scope=sha(encode(scope)), records=rows)
    snapshot = dict(scope=scope, sources=sources, index=index, relations=relations, syntax=syntax)
    costs["projection"] = perf_counter_ns() - start
    return parse(encode(snapshot))
