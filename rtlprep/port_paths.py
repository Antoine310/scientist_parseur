"""Bounded directed walks over trusted signal context receipts."""
from collections import defaultdict
from copy import deepcopy

from .compact_paths import present
from .native_delivery import MAX_REPLY
from .native_ledger import require
from . import path_conditions
from .signal_context import DECISIONS
from .operator_lookup import encode

MAX_PATHS = 4096
MAX_LINKS = 2000000
SCOPE = ("Structural port paths in producer-to-consumer order. Null via means shared symbol. "
         "A site is a candidate assignment, not evidence of influence, execution or latency. "
         "No repeated port. Missing links do not establish absence.")


def key(row):
    return row["instance"], row["slot"]


class PortPaths:
    def __init__(self, view):
        self.view = view
        self.rows = {}
        sources, writers = defaultdict(list), defaultdict(list)
        for row in view.data["items"]:
            address = key(row)
            require(address not in self.rows, "duplicate port")
            self.rows[address] = row
            if row["status"] in ("excluded", "unknown_endpoint"):
                require("producer_symbol" not in row and "consumer_symbol" not in row, "excluded endpoint")
                continue
            a, b = row["producer_symbol"], row["consumer_symbol"]
            paths = [row["parent"], row["instance"]]
            require(row["direction"] in ("In", "Out") and [a[0], b[0]] ==
                    (paths if row["direction"] == "In" else paths[::-1]), "direction")
            sources[tuple(a)].append(address)
            for field, endpoint in (("writers", a), ("readers", b)):
                sites = row[field]
                require(len(set(map(tuple, sites))) == len(sites), "duplicate site")
                for path, slot in sites:
                    require(path == endpoint[0], "site instance")
                    fact = view.data["facts"][path][str(slot)]
                    require(key(fact) == (path, slot) and fact["status"] == "physical"
                            and fact["family"] == "assignment", "site identity")
                    if field == "writers":
                        writers[path, slot].append(address)
        self.forward, self.backward = defaultdict(list), defaultdict(list)
        remaining = MAX_LINKS
        for address, row in self.rows.items():
            if "consumer_symbol" not in row:
                continue
            links = [(None, sources.get(tuple(row["consumer_symbol"]), ()))]
            links.extend((tuple(s), writers.get(tuple(s), ())) for s in row["readers"])
            for via, destinations in links:
                for dest in destinations:
                    if address != dest:
                        remaining -= 1
                        require(remaining >= 0, "link budget")
                        self.forward[address].append((dest, via))
                        self.backward[dest].append((address, via))

    def query(self, name: str, kind: str = "signal", instance: str = "",
              direction: str = "downstream", depth: int = 4, offset: int = 0, limit: int = 10,
              conditions: bool = False, presentation: str = "standard"):
        require(type(conditions) is bool and (not conditions or self.view.header["schema"] == DECISIONS),
                "conditions require v3")
        require(direction in ("upstream", "downstream") and type(depth) is int and 1 <= depth <= 8
                and type(offset) is int and offset >= 0, "invalid traversal")
        # Share name resolution, input bounds and ambiguity semantics with the direct view.
        summary = self.view.query(name, kind, instance, limit=limit)
        seeds = [key(r) for r in self.view.index.get((kind, name), ()) if not instance or r["instance"] == instance]
        upstream = direction == "upstream"
        graph = self.backward if upstream else self.forward
        paths = [((s,), ()) for s in seeds[:MAX_PATHS]]
        truncated = len(paths) < len(seeds)
        # List iteration visits appended prefixes breadth first.
        for nodes, sites in paths:
            if truncated:
                break
            if len(nodes) == depth:
                continue
            for dest, via in graph.get(nodes[-1], ()):
                if dest in nodes:
                    continue
                if len(paths) >= MAX_PATHS:
                    truncated = True
                    break
                paths.append((nodes+(dest,), sites+(via,)))
        require(offset <= len(paths), "invalid offset")

        def page(count):
            rows, facts, indices, items = {}, {}, set(), []
            for nodes, sites in paths[offset:offset+count]:
                links = graph.get(nodes[-1], ())
                returns = sum(dest in nodes for dest, _ in links)
                if upstream:
                    nodes, sites = nodes[::-1], sites[::-1]
                for node in nodes:
                    if node not in rows:
                        r = self.rows[node]
                        rows[node] = {k: v for k, v in r.items() if k not in ("writers", "readers")}
                        if r["source"] is not None:
                            indices.add(r["source"][0])
                for site in sites:
                    if site is None:
                        continue
                    p, slot = site
                    fact = self.view.data["facts"][p][str(slot)]
                    facts.setdefault(p, {})[str(slot)] = fact
                    indices.add(fact["span"][0][0])
                    indices.update(g["span"][0][0] for g in fact["guards"])
                items.append(dict(ports=[list(n) for n in nodes],
                                  via=[list(s) if s else None for s in sites],
                                  blocked_returns=returns, extensions=len(links)-returns))
                if conditions:
                    items[-1]["conditions"] = path_conditions.annotate(self, nodes, sites)
            files = {str(i): self.view.data["files"][i] for i in sorted(indices)}
            more = offset+count < len(paths)
            response = dict(self.view.header, scope=SCOPE, status=summary["status"], seeds=len(seeds),
                        query=dict(name=name, kind=kind, instance=instance, direction=direction,
                                   depth=depth, limit=limit, offset=offset),
                        enumerated=len(paths), truncated=truncated, paths=items, ports=list(rows.values()),
                        facts=facts, files=files, checksums={f: self.view.data["checksums"][f] for f in files.values()},
                        page_status="budget" if more and not count else "more" if more else "end",
                        next_offset=offset+count if more and count else None)

            if conditions:
                response["query"]["conditions"] = True
                response["scope"] += " " + path_conditions.SCOPE
            return response

        count = min(limit, len(paths)-offset)
        while True:
            result = page(count)
            if len(encode(result)) <= MAX_REPLY:
                return present(deepcopy(result), presentation)
            require(count > 0, "header exceeds budget")
            count //= 2
