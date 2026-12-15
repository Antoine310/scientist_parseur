"""Offline local chain evidence. No user-supplied source paths in MCP."""
from collections import defaultdict
from functools import lru_cache
import sys
from typing import Any

from .census_query import _load
from .native_context import paths, predicates
from .native_delivery import MAX_BYTES, MAX_REPLY
from .native_ledger import require
from .operator_lookup import encode
from .raw_anchors import source_bytes

SCHEMA = "native_chain_packets_v1"
SCOPE = "local_two_edges_qualified_if_only_no_execution_or_priority"


def build(root, delivery, branches, chains, scopes):
    ids = {k: delivery[k] for k in ("configuration_id", "population_sha256")}
    require(all(report[k] == v for report in (branches, chains, scopes) for k, v in ids.items()), "population")
    writes = {(r["instance"], r["slot"]): r for r in delivery["items"] if r["status"] == "physical"}

    @lru_cache(maxsize=32)
    def lines(i):
        name = delivery["files"][i]
        return source_bytes(root, name, delivery["checksums"][name]).decode().split("\n")

    items = {}
    for path, block in chains["items"].items():
        groups = paths(block["edges"])
        if not groups:
            continue
        used = {slot for group in groups.values() for triple in group for slot in triple}
        scoped = scopes["items"].get(path, [])
        raw = branches["items"].get(path, [])
        predicates(block, scoped, raw)
        by_slot = {r["slot"]: r for r in raw}
        guards, conditions = defaultdict(list), {}
        links = list(block["guards"])
        for r in scoped:
            if r["status"] == "resolved":
                links.extend([r["slot"], j, side] for j, side in r["links"])
        for i, j, side in links:
            if i not in used:
                continue
            guards[str(i)].append([j, side])
            span = by_slot[j]["predicate"]
            (f, a, _), (g, b, _) = span
            require(f == g and 1 <= a <= b <= len(lines(f)), "predicate span")
            conditions[str(j)] = dict(span=span, lines=lines(f)[a-1:b])
        items[path] = dict(paths={str(end): sorted(group) for end, group in groups.items()},
                           writes={str(i): writes[path, i] for i in used},
                           guards=dict(guards), predicates=conditions)
    return dict(schema=SCHEMA, **ids, files=delivery["files"], checksums=delivery["checksums"], items=items)


class Packets:
    def __init__(self, path, checksum):
        data, actual = _load(path, MAX_BYTES)
        require(checksum == actual and data["schema"] == SCHEMA, "untrusted chain snapshot")
        self.data = data
        self.header = dict(configuration_id=data["configuration_id"], population_sha256=data["population_sha256"],
                           snapshot_sha256=actual, scope=SCOPE)

    def query(self, instance: str, slot: int) -> dict:
        require(isinstance(instance, str) and 0 < len(instance) <= 4096
                and type(slot) is int and 0 <= slot < 500000, "invalid address")
        block = self.data["items"].get(instance)
        triples = block["paths"].get(str(slot)) if block else None
        if not triples:
            return dict(self.header, status="no_path_in_view", instance=instance, slot=slot)
        ids = sorted({str(i) for t in triples for i in t})
        writes = [block["writes"][i] for i in ids]
        guards = {i: block["guards"][i] for i in ids if i in block["guards"]}
        conditions = {str(j): block["predicates"][str(j)] for pairs in guards.values() for j, _ in pairs}
        indices = {r["span"][0][0] for r in [*writes, *conditions.values()]}
        files = {str(i): self.data["files"][i] for i in sorted(indices)}
        result = dict(self.header, status="present", instance=instance, slot=slot,
                      paths=triples, writes=writes, guards=guards, predicates=conditions, files=files,
                      checksums={name: self.data["checksums"][name] for name in files.values()})
        require(len(encode(result)) <= MAX_REPLY, "chain response budget")
        return result


def serve(path: str, checksum: str) -> None:
    from mcp.server import MCPServer
    data = Packets(path, checksum)
    server = MCPServer("RTLPrep local chains")

    @server.tool(structured_output=True)
    def rtl_native_chain(instance: str, slot: int) -> dict[str, Any]:
        """Get all simple two-edge paths ending at slot. Qualified if arms only.
        yes/no means then/else. No path in this view does not prove independence.
        Source coordinates are file index, line and column. No execution or priority implied.
        """
        return data.query(instance, slot)

    server.run(transport="stdio")


if __name__ == "__main__":
    serve(*sys.argv[1:])
