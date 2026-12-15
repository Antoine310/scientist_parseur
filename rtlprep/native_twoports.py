"""Directed pairs of ports with either a shared symbol or one local assignment."""
from collections import Counter, defaultdict

from .native_ledger import require


def compose(crossings, chains):
    ids = {k: crossings[k] for k in ("configuration_id", "population_sha256")}
    require(all(chains[k] == v for k, v in ids.items()), "population")
    starts, bridges = defaultdict(list), defaultdict(list)
    ports = crossings["items"]
    require(len({(p["instance"], p["slot"]) for p in ports}) == len(ports), "duplicate port")
    for j, port in enumerate(ports):
        if port["status"] in ("excluded", "unknown_endpoint"):
            continue
        a, b = port["source"], port["sink"]
        expected = [port["parent"], port["instance"]]
        require(port["direction"] in ("In", "Out") and [a[0], b[0]] ==
                (expected if port["direction"] == "In" else expected[::-1]), "direction")
        starts[tuple(a)].append(j)
    for path, block in chains["items"].items():
        targets = dict(block["targets"])
        for slot, reads in block["reads"]:
            if slot in targets:
                for symbol in reads:
                    bridges[path, symbol].append((slot, (path, targets[slot])))
    rows, counts = [], Counter()
    budget = 2000000
    for i, first in enumerate(ports):
        if first["status"] in ("excluded", "unknown_endpoint"):
            continue
        sink = tuple(first["sink"])
        for slot, source in [(None, sink), *bridges.get(sink, ())]:
            for j in starts.get(source, ()):
                budget -= 1
                require(budget >= 0, "two-port budget")
                if i == j:
                    continue
                last = ports[j]
                pairs = len(first["writers"])*len(last["readers"])
                same = first["source"][0] == last["sink"][0]
                rows.append(dict(first=i, second=j, via=slot, endpoint_pairs=pairs,
                                 returns_to_instance=same))
                counts["shared" if slot is None else "assignment"] += 1
                counts["with_endpoints"] += int(bool(pairs))
                counts["endpoint_pairs"] += pairs
                counts["returns"] += int(same)
    return dict(schema="native_two_ports_v1", **ids, items=rows, totals=dict(counts))
