"""Bounded name-based access to direct port crossings in a trusted snapshot."""
import argparse
from collections import defaultdict
from copy import deepcopy
from functools import lru_cache
import sys
from typing import Any

from .census_query import _load
from .native_context import predicates
from .native_crossings import join
from .native_delivery import MAX_BYTES, MAX_REPLY
from .native_ledger import keyed, require
from .operator_lookup import encode
from .raw_anchors import source_bytes

SCHEMA = "signal_context_v1"
TIMED = "signal_context_v2"
DECISIONS = "signal_context_v3"
INPUTS = ("native_direct_ports_v1", "native_port_crossings_v1", "native_delivery_v1",
          "native_chains_v1", "native_branch_spans_v1", "native_scoped_branches_v1")
SCOPE = ("Direct connections only. Assignment sites are structural candidates. "
         "Guard yes/no means then/else. No priority, execution, latency or influence inferred. "
         "Missing data cannot establish absence.")


def build(root, ports, crossings, delivery, chains, branches, scopes):
    reports = (ports, crossings, delivery, chains, branches, scopes)
    ids = {k: ports[k] for k in ("configuration_id", "population_sha256")}
    require(tuple(r["schema"] for r in reports) == INPUTS, "schema mismatch")
    require(all(r[k] == v for r in reports for k, v in ids.items()), "population mismatch")
    bindings, links = keyed(ports["items"]), keyed(crossings["items"])
    require(bindings.keys() == links.keys(), "port partition")
    # Replay the symbol-to-site join before accepting a persisted list of sites.
    bound = {}
    for key, link in links.items():
        if "refusal" in bindings[key]:
            continue
        if link["status"] == "unknown_endpoint":
            bound[key] = None
            continue
        outer, inner = link["source"], link["sink"]
        if link["direction"] == "Out":
            outer, inner = inner, outer
        require(outer[0] == link["parent"] and inner[0] == key[0], "endpoint path")
        bound[key] = outer[1], inner[1]
    expected, totals = join(ports["items"], bound, chains["items"])
    require(keyed(expected) == links and totals == crossings["totals"], "crossing drift")
    writes = keyed(delivery["items"])
    files, checksums = delivery["files"], delivery["checksums"]

    @lru_cache(maxsize=32)
    def lines(i):
        require(type(i) is int and 0 <= i < len(files), "file index")
        name = files[i]
        return source_bytes(root, name, checksums[name]).decode().split("\n")

    @lru_cache(maxsize=None)
    def control(path):
        block = chains["items"][path]
        raw = branches["items"].get(path, [])
        scoped = scopes["items"].get(path, [])
        predicates(block, scoped, raw)
        by_slot = {r["slot"]: r["predicate"] for r in raw if "predicate" in r}
        edges = defaultdict(list)
        unresolved = set()
        for i, j, side in block["guards"]:
            edges[i].append((j, side))
        for r in scoped:
            if r["status"] == "resolved":
                edges[r["slot"]].extend(r["links"])
            else:
                unresolved.add(r["slot"])
        return by_slot, edges, unresolved

    facts = {}

    def reference(path, slot):
        table = facts.setdefault(path, {})
        if str(slot) not in table:
            w = writes[path, slot]
            require(w["status"] == "physical" and w["family"] == "assignment", "write mismatch")
            spans, edges, unresolved = control(path)
            guards = []
            for j, side in edges[slot]:
                span = spans[j]
                (i, start, _), (end_file, end, _) = span
                require(i == end_file and 1 <= start <= end <= len(lines(i)), "guard bounds")
                guards.append(dict(slot=j, arm=side, span=span, lines=lines(i)[start-1:end]))
            table[str(slot)] = dict(w, guards=guards,
                                    guard_status="unresolved" if slot in unresolved else "if_view_only")
        return [path, slot]

    rows = []
    for key, port in sorted(bindings.items()):
        link = links[key]
        row = dict(port, status=link["status"])
        if "signal" in port:
            row["flow"] = "child_to_parent" if port["direction"] == "Out" else "parent_to_child"
        if "source" in link:
            row.update(producer_symbol=link["source"], consumer_symbol=link["sink"],
                       writers=[reference(link["source"][0], i) for i in link["writers"]],
                       readers=[reference(link["sink"][0], i) for i in link["readers"]])
        rows.append(row)
    return dict(schema=SCHEMA, **ids, files=files, checksums=checksums, facts=facts, items=rows)


class SignalContext:
    def __init__(self, path, checksum):
        data, actual = _load(path, MAX_BYTES)
        require(checksum == actual and data["schema"] in (SCHEMA, TIMED, DECISIONS), "untrusted snapshot")
        self.data = data
        self.header = dict(configuration_id=data["configuration_id"],
                           population_sha256=data["population_sha256"], snapshot_sha256=actual,
                           schema=data["schema"], scope=SCOPE + (
                               " Event tuples are [edge, name, slot]. NBA only if reached. No clock/reset role inferred."
                               if data["schema"] in (TIMED, DECISIONS) else ""))
        self.index = defaultdict(list)
        for row in data["items"]:
            self.index["port", row["port"]].append(row)
            if "signal" in row:
                for name in {row["signal"], row["signal"].rsplit(".", 1)[-1]}:
                    self.index["signal", name].append(row)

    def decision(self, instance: str, slot: int) -> dict:
        require(self.data["schema"] == DECISIONS and isinstance(instance, str)
                and 0 < len(instance) <= 4096 and type(slot) is int and 0 <= slot < 2**31,
                "invalid decision query")
        key = str(slot)
        item = self.data["decisions"].get(instance, {}).get(key)
        result = dict(self.header, instance=instance, slot=slot,
                      scope="Local ordered NBA paths only. No cross-process priority, execution or latency inferred.",
                      conditions="One process activation, whole target, no aliases or side effects. "
                      "No feasibility claim. no includes unknown truth. last=null means no write here. "
                      "Global retention also requires no other update.")
        if item is None:
            return dict(result, status="not_in_view")
        info = self.data["facts"][instance][key]["timing"]
        name = self.data["files"][info["span"][0][0]]
        result.update(item, timing=info, file=name, checksum=self.data["checksums"][name])
        if len(encode(result)) > MAX_REPLY:
            return dict(self.header, instance=instance, slot=slot, status="budget")
        return deepcopy(result)

    def query(self, name: str, kind: str = "signal", instance: str = "",
              detail: bool = False, offset: int = 0, limit: int = 10) -> dict:
        require(kind in ("port", "signal") and isinstance(name, str) and 0 < len(name) <= 4096
                and isinstance(instance, str) and len(instance) <= 4096 and type(detail) is bool
                and type(offset) is int and offset >= 0 and type(limit) is int and 1 <= limit <= 50,
                "invalid query")
        rows = [r for r in self.index.get((kind, name), ()) if not instance or r["instance"] == instance]
        require(offset <= len(rows), "invalid offset")
        identities = {(r["instance"], r["slot"]) if kind == "port" else
                      (r["signal"], r["parent"], tuple(r.get("producer_symbol" if r["direction"] == "In"
                                                             else "consumer_symbol", ()))) for r in rows}
        status = "not_in_view" if not rows else "ambiguous" if len(identities) > 1 else "matched"
        base = dict(self.header, query=dict(name=name, kind=kind, instance=instance, detail=detail,
                                            offset=offset, limit=limit),
                    status=status, identities=len(identities), known=len(rows))

        def page(count):
            selected = deepcopy(rows[offset:offset+count])
            facts, indices = {}, set()
            for row in selected:
                if row["source"] is not None:
                    indices.add(row["source"][0])
                if not detail and "writers" in row:
                    row["writer_count"] = len(row.pop("writers"))
                    row["reader_count"] = len(row.pop("readers"))
                    del row["producer_symbol"], row["consumer_symbol"]
                if detail:
                    for path, slot in row.get("writers", []) + row.get("readers", []):
                        w = self.data["facts"][path][str(slot)]
                        facts.setdefault(path, {})[str(slot)] = w
                        indices.add(w["span"][0][0])
                        indices.update(g["span"][0][0] for g in w["guards"])
            files = {str(i): self.data["files"][i] for i in sorted(indices)}
            more = offset+count < len(rows)
            blocked = more and not count
            return dict(base, items=selected, facts=deepcopy(facts), files=files,
                        checksums={f: self.data["checksums"][f] for f in files.values()},
                        returned=count, page_status="budget" if blocked else "more" if more else "end",
                        next_offset=offset+count if more and count else None)

        count = min(limit, len(rows)-offset)
        while True:
            result = page(count)
            if len(encode(result)) <= MAX_REPLY:
                return result
            require(count > 0, "header exceeds budget")
            count //= 2


def serve(view, encoder=None):
    from mcp.server import MCPServer
    server = MCPServer("RTLPrep signal context")

    @server.tool(structured_output=True)
    def rtl_signal_context(name: str, kind: str = "signal", instance: str = "",
                           detail: bool = False, offset: int = 0, limit: int = 10) -> dict[str, Any]:
        """Find direct parent signal (full or leaf name) or child port (kind=port).
        instance filters the child path. detail includes physical assignments and qualified
        if guards. Follow next_offset. Ambiguity and absent sites imply no behavioral conclusion.
        """
        return view.query(name, kind, instance, detail, offset, limit)

    from .port_paths import PortPaths
    graph = PortPaths(view)

    @server.tool(structured_output=True)
    def rtl_port_paths(name: str, kind: str = "signal", instance: str = "",
                       direction: str = "downstream", depth: int = 4,
                       offset: int = 0, limit: int = 10,
                       conditions: bool = False, presentation: str = "standard") -> dict[str, Any]:
        """Trace a named signal or child port upstream or downstream. Depth counts ports.
        On v3 use conditions for local arms, alternatives and conditional NBA steps.
        presentation=auto uses self-contained tables if smaller in JSON bytes.
        Includes seeds and prefixes. Follow next_offset and check truncated and extensions.
        """
        return graph.query(name, kind, instance, direction, depth, offset, limit, conditions, presentation)

    if view.data["schema"] == DECISIONS:
        @server.tool(structured_output=True)
        def rtl_nba_decision(instance: str, slot: int) -> dict[str, Any]:
            """Use a detailed edge NBA fact's instance and slot to see local paths and last writes."""
            return view.decision(instance, slot)

    if encoder is not None:
        from .path_budget import PathBudget
        session = PathBudget(graph, encoder)

        @server.tool(structured_output=True)
        def rtl_path_budget(request: dict[str, Any]) -> dict[str, Any]:
            """Start with name, tokens and optional kind, instance, direction, depth.
            Resume with only resume from the last reply. One active query per server.
            A new start replaces it. Budget covers canonical arguments and structured replies.
            Only stop=end completes the bounded search. Budget refusal never establishes absence.
            """
            return session.call(request)

    server.run(transport="stdio")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("snapshot")
    cli.add_argument("sha256")
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--name")
    mode.add_argument("--slot", type=int)
    mode.add_argument("--paths")
    mode.add_argument("--budget-paths")
    cli.add_argument("--ranks")
    cli.add_argument("--tokens", type=int)
    cli.add_argument("--direction", choices=("upstream", "downstream"), default="downstream")
    cli.add_argument("--presentation", choices=("standard", "compact", "auto"), default="standard")
    cli.add_argument("--conditions", action="store_true")
    cli.add_argument("--depth", type=int, default=4)
    cli.add_argument("--kind", choices=("signal", "port"), default="signal")
    cli.add_argument("--instance", default="")
    cli.add_argument("--detail", action="store_true")
    cli.add_argument("--offset", type=int, default=0)
    cli.add_argument("--limit", type=int, default=10)
    mode.add_argument("--stdio", action="store_true")
    args = cli.parse_args()
    if args.tokens is not None and args.budget_paths is None:
        cli.error("--tokens requires --budget-paths")
    if args.ranks and not args.stdio and args.budget_paths is None:
        cli.error("--ranks requires --budget-paths or --stdio")
    if args.budget_paths is not None and (args.offset or args.limit != 10 or args.detail):
        cli.error("--budget-paths uses automatic pagination and detail")
    if args.presentation != "standard" and args.paths is None:
        cli.error("--presentation requires --paths")
    if args.conditions and args.paths is None:
        cli.error("--conditions requires --paths")
    view = SignalContext(args.snapshot, args.sha256)
    encoder = None
    if args.ranks:
        from pathlib import Path
        from .offline_tokens import tokenizer
        encoder = tokenizer(Path(args.ranks))
    if args.stdio:
        serve(view, encoder)
    elif args.budget_paths is not None:
        if encoder is None or args.tokens is None:
            cli.error("--budget-paths requires --tokens and --ranks")
        from .path_budget import PathBudget, rollout
        from .port_paths import PortPaths
        request = dict(name=args.budget_paths, tokens=args.tokens, kind=args.kind, instance=args.instance,
                       direction=args.direction, depth=args.depth)
        for reply in rollout(PathBudget(PortPaths(view), encoder), request):
            sys.stdout.buffer.write(encode(reply)+b"\n")
    elif args.paths is not None:
        from .port_paths import PortPaths
        result = PortPaths(view).query(args.paths, args.kind, args.instance, args.direction,
                                       args.depth, args.offset, args.limit, args.conditions, args.presentation)
        sys.stdout.buffer.write(encode(result)+b"\n")
    elif args.slot is not None:
        sys.stdout.buffer.write(encode(view.decision(args.instance, args.slot))+b"\n")
    else:
        sys.stdout.buffer.write(encode(view.query(args.name, args.kind, args.instance,
                                                 args.detail, args.offset, args.limit))+b"\n")
