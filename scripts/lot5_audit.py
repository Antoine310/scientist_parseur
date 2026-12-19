"""Recount serialized results using the native census, physical receipts and manual table."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.raw_anchors import source_bytes
from scripts.h14_unfiltered import SCOPE
from scripts.lot3_hybrid import inputs
from scripts.lot5_oracles import CASES, RECEIVERS


def check_path(row: dict, edges: dict, limit: int):
    # Independent expansion by layers, with no visited-symbol pruning.
    names = {row["symbol"]}
    seen = {}
    forward = row["direction"] == "In"
    for level in range(1, limit + 2):
        upcoming = set()
        for slot, edge in edges.items():
            src, dst = set(edge["reads"]), {edge["target"]}
            if not forward:
                src, dst = dst, src
            if names & src:
                seen.setdefault(slot, level)
                upcoming.update(dst)
        names = upcoming
    expected = [[s, d] for s, d in sorted(seen.items()) if d <= limit]
    require(row["walk"] == dict(distance=expected, frontier=sorted(s for s in seen if seen[s] > limit))
            and {s for s, d in expected if d == 1} == {s for s, _, _ in row["sites"]}, "walk drift")


def audit(doc: dict, data: dict, root: Path, stem: str) -> dict:
    c, old = data["native-census"], data["nba-decisions"]
    cases = CASES[stem]
    require(doc["configuration"] == c["configuration_id"] and doc["population"] == c["population_sha256"]
            and doc["files"] == c["files"] and doc["checksums"] == c["configuration"]["files"]
            and doc["depth"] == 4 and doc["schema"] == "port_search_v1", "metadata")
    rows = {(r["owner"], r["port"]): r for r in doc["rows"]}
    historic = {(p["instance"], p["port"]): p for p in old["items"] if p["instance"] in cases}
    require(rows.keys() == historic.keys() == {(o, name) for o, (_, group) in cases.items() for name in group}
            and len(rows) == len(doc["rows"]) and doc["graph"].keys() == cases.keys(), "population")
    delivery = {(r["instance"], r["slot"]): r for r in data["native-delivery"]["items"]
                if r["instance"] in cases and r["family"] == "assignment"}
    methods = ("lexical", "syntax", "active_syntax", "relations")
    totals = {m: dict(tp=0, fp=0, fn=0, exact=0) for m in methods}
    refs, reached, refused, files = set(), set(), [], {}
    for owner, (file, gold) in cases.items():
        edges = {e["slot"]: e for e in doc["graph"][owner]}
        sites = {s: at for s, (kind, role, at) in enumerate(c["instances"][owner]["sites"])
                 if (kind, role) == ("assignment", "body")}
        require(edges.keys() == sites.keys() and len(edges) == len(doc["graph"][owner]), "body sites")
        for slot, at in sites.items():
            fact, e = delivery[owner, slot], edges[slot]
            require(c["files"][at[0]] == file and at[1:] == e["at"], "site identity")
            if fact["status"] == "refused":
                refused.append(fact)
            else:
                require(fact["status"] == "physical" and fact["span"][0] == at
                        and fact["lhs"][0] == e["target"].split(".")[-1]
                        and e["nba"] == (fact["operator"] == "<="), "delivery drift")
        for port, expected in gold.items():
            row, p = rows[owner, port], historic[owner, port]
            require(row["expected"] == expected and row["file"] == file and row["parent"] == p["parent"]
                    and row["connection"] == p["slot"] and row["anchor"] == p["source"]
                    and row["actual"] == p.get("signal") and row["refusal"] == p.get("refusal")
                    and row["previous"] == p["status"] and row["direction"] == p["direction"]
                    and row["symbol"] == owner + "." + port, "query drift")
            f, line, col = row["pin"]
            name = c["files"][f]
            if name not in files:
                files[name] = source_bytes(root, name, doc["checksums"][name]).splitlines()
            require(files[name][line-1][col-2:col+len(port)-1] == ("." + port).encode(), "parent pin")
            # In these files each selected line maps to one assignment per generate copy.
            wanted = [[s, *at[1:]] for s, at in sites.items() if at[1] in expected]
            require(wanted == row["sites"] and sorted(l for s, l, col in wanted) == expected
                    and row["lines"]["relations"] == sorted(set(expected)), "missing or surplus instance")
            reached.update((owner, s) for s, _, _ in wanted)
            check_path(row, edges, 4)
            key = owner.split(".")[-1], port
            if key in RECEIVERS:
                points = [(edges[s]["at"][0], d) for s, d in row["walk"]["distance"]]
                require(sorted(points) == sorted(RECEIVERS[key].items()), "receiver path")
            external = sorted(s for role in ("writers", "readers") for o, s in p.get(role, [])
                              if o not in SCOPE and stem == "cva6-rv64")
            require(external == row["external"] and set(external) <= {s for s, _, _ in wanted}, "legacy links")
            refs.update((owner, s) for s in external)
            for mode in methods:
                result = row["lines"][mode]
                require(result == sorted(set(result)), "line order")
                a = totals[mode]
                a["exact"] += result == sorted(set(expected))
                for line in set(expected + result):
                    a["fn" if line not in result else "fp" if line not in expected else "tp"] += 1
    stats = doc["stats"]
    require(refused == doc["delivery_refusals"] and totals == stats["by_method"]
            and stats["external"] == len(refs) == (39 if stem == "cva6-rv64" else 0)
            and stats["distinct"] == len(reached) and stats["queries"] == len(rows)
            and stats["expanded"] == sum(len(r["sites"]) for r in rows.values())
            and stats["empty"] == sum(not r["sites"] for r in rows.values())
            and stats["excluded"] == sum(p["status"] == "excluded" for p in historic.values())
            and stats["bindings"] == sum("signal" in p for p in historic.values())
            and stats["renamed"] == sum(p["signal"].split(".")[-1] != p["port"]
                                        for p in historic.values() if "signal" in p), "summary drift")
    return dict(queries=len(rows), body=sum(map(len, doc["graph"].values())),
                refusals=len(refused), links=sum(len(r["external"]) for r in rows.values()))


if __name__ == "__main__":
    reports, root, stem, output = sys.argv[1:]
    raw = Path(output).read_bytes()
    print(sha256(raw).hexdigest(), audit(json.loads(raw), inputs(Path(reports), stem), Path(root), stem))
