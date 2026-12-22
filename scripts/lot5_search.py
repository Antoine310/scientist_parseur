"""Compare four navigation methods on pinned child-port populations."""
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.hierarchy_search import MODES, InstanceIndex, Source
from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.native_ledger import require
from rtlprep.native_spans import bounds
from rtlprep.operator_lookup import encode
from rtlprep.raw_anchors import source_bytes
from rtlprep.runner import fingerprint
from scripts.h14_unfiltered import project, SCOPE
from scripts.lot3_hybrid import inputs


def collect(root: Path, c: dict, owners: set) -> tuple[dict, dict]:
    """Rebuild the index without historical reader/writer answers or expected lines."""
    cfg = c["configuration"]
    design = Design(root / "design.json", cfg["top"], tuple(root / p for p in cfg["sources"]),
                    tuple(root / p for p in cfg["includes"]), tuple(cfg["defines"]))
    sources, indices, files = {}, {}, {}

    def visit(owner, slot, family, node, locate):
        if owner not in owners:
            return
        if family == "instance":
            at = locate(node.definition.location)
            require(at, "unanchored child")
            path = files[owner] = c["files"][at[0]]
            if path not in sources:
                sources[path] = Source.parse(source_bytes(root, path, cfg["files"][path]))
            indices[owner] = InstanceIndex(node, sources[path], locate)
        if family == "assignment" and c["instances"][owner]["sites"][slot][1] == "body":
            start, end = bounds(node.syntax, locate)
            require(start[:2] == end[:2] and c["files"][start[0]] == files[owner], "assignment span")
            indices[owner].add(slot, node, tuple(start[1:]))

    fresh = census(design, root, observe_location=visit)
    require(fresh == dict(c, source_fingerprint=fingerprint(design)), "census drift")
    require(indices.keys() == owners, "missing owner")
    return indices, files


def score(rows: list) -> dict:
    summary = {}
    for mode in MODES:
        tp = fp = fn = exact = 0
        for row in rows:
            expected, got = set(row["expected"]), set(row["lines"][mode])
            tp += len(expected & got)
            fp += len(got - expected)
            fn += len(expected - got)
            exact += got == expected
        summary[mode] = dict(tp=tp, fp=fp, fn=fn, exact=exact)
    return summary


def run(reports: Path, root: Path, stem: str) -> dict:
    from scripts.lot5_oracles import CASES

    data = inputs(reports, stem)
    c, context = data["native-census"], data["nba-decisions"]
    cases = CASES[stem]
    h16 = stem == "cva6-rv64"
    ports = ([p for p in project(context)["items"] if p["instance"] not in SCOPE] if h16
             else [p for p in context["items"] if p["instance"] in cases])
    require({p["instance"] for p in ports} == cases.keys(), "child population")
    indices, files = collect(root.resolve(), c, set(cases))
    refs = {(p["instance"], s) for p in ports for role in ("writers", "readers")
            for o, s in p.get(role, []) if h16 and o == p["instance"]}
    rows, graph, recovered = [], {}, set()
    refused = [r for r in data["native-delivery"]["items"] if r["instance"] in cases
               and r["family"] == "assignment" and r["status"] == "refused"
               and c["instances"][r["instance"]]["sites"][r["slot"]][1] == "body"]
    for owner, (path, oracle) in sorted(cases.items()):
        index = indices[owner]
        connections = [p for p in ports if p["instance"] == owner]
        slots = [s for s, (f, _, _) in enumerate(c["instances"][owner]["sites"]) if f == "connection"]
        require(files[owner] == path and [p["slot"] for p in connections] == slots
                and [p["port"] for p in connections] == list(index.ports)
                and index.ports.keys() == oracle.keys(), "port population")
        graph[owner] = [asdict(e) for e in index.edges]
        for p in connections:
            name = p["port"]
            row = index.search(name)
            at = p["source"]
            require(row["direction"] == p["direction"] == ("Out" if name.endswith("_o") else "In")
                    and at == c["instances"][owner]["sites"][p["slot"]][2]
                    and (at is None) == (p.get("refusal") == "no_expression")
                    and (at is None or at[0] == row["pin"][0]),
                    "port identity")
            require(row["actual"] == p.get("signal"), "binding drift")
            if row["actual"]:
                require(row in index.from_actual(row["actual"]), "lost renamed port")
            expected = oracle[name]
            require(sorted(line for _, line, _ in row["sites"]) == expected, "multiplicity " + name)
            external = []
            if h16:
                for key in ("readers", "writers"):
                    for other, slot in p.get(key, []):
                        if other in SCOPE:
                            continue
                        require(other == owner and key == ("readers" if row["direction"] == "In" else "writers"),
                                "historical role")
                        fact = context["facts"][other][str(slot)]
                        anchor = fact["span"][0]
                        require(c["files"][anchor[0]] == path and (slot, *anchor[1:]) in row["sites"],
                                "historical site")
                        external.append(slot)
                        recovered.add((owner, slot))
            rows.append(dict(row, expected=expected, file=path, parent=p["parent"],
                             connection=p["slot"], refusal=p.get("refusal"), anchor=at,
                             previous=p["status"], external=sorted(external)))
    require(refs == recovered and len(refs) == (39 if h16 else 0), "reference population")
    stats = dict(queries=len(rows), empty=sum(not r["expected"] for r in rows),
                 excluded=sum(r["previous"] == "excluded" for r in rows),
                 bindings=sum(bool(r["actual"]) for r in rows),
                 renamed=sum(bool(r["actual"]) and r["port"] != r["actual"].split(".")[-1] for r in rows),
                 expanded=sum(len(r["expected"]) for r in rows), external=len(refs),
                 distinct=len({(r["owner"], s) for r in rows for s, _, _ in r["sites"]}),
                 by_method=score(rows))
    return dict(schema="port_search_v1", configuration=c["configuration_id"],
                population=c["population_sha256"], files=c["files"],
                checksums=c["configuration"]["files"], depth=4, graph=graph, rows=rows, stats=stats,
                delivery_refusals=refused)


if __name__ == "__main__":
    reports, root, stem, output = sys.argv[1:]
    result = run(Path(reports), Path(root), stem)
    raw = encode(result)
    Path(output).write_bytes(raw)
    print(stem, sha256(raw).hexdigest(), json.dumps(result["stats"]))
