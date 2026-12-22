"""Offline assignment provenance for the fixed H16 development corpus. No API."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from rtlprep.native_ledger import keyed, require
from rtlprep.operator_lookup import encode
from scripts.h11_search import snapshot
from scripts.h13_messages import BASE, FILES, INTRO
from scripts.h14_unfiltered import KEY, SCOPE, project
from scripts.h15_compare import GUIDE
from scripts.h15_tables import render, restore
from scripts.lot1_overlap import compare, read_pinned
from scripts.lot2_native import replay

PINS = {
    "native-census": "1c2e567f4079a4dce602f1e6cbe0e2603e6dc3ec62ae31c8dda590142b2da04d",
    "native-delivery": "7ddd209a8ba4ed6cbdbd1bef727757002f71b3a12966be49cd095f589ba76ce0",
    "native-ports": "f51c2ebdec648e381704e6616d4e865a449f966f611ff93bd869558b6773a28c",
    "native-adapters": "33a1236189af29362e1cac4a7cfca82a378b37375f72676dbb0c7605d5b02412",
    "native-written": "ef26b049330597e44d2471882565e4812f0eb4ba3bb0cf2ba306c1931c813c42",
    "native-chains": "9c7e585e39930e796e797c144b3ad07a55783fd4d289066b99288a32cebbe4d1",
    "native-crossings": "97449b9841e9d56cb1bdbd575e6761448de578ab5a68445367558ed1a10febe9",
    "nba-decisions": "a1aa076158681902c1b813cd407981150bace4502a22e2bf98f291651aa335a1",
}


def load_report(path: Path, name: str) -> dict:
    if name != "native-census":
        return read_pinned(path, PINS[name])
    # Absolute checkout prefixes vary. Pin all portable fields before using paths.
    report = json.loads(path.read_bytes())
    portable = {k: v for k, v in report.items() if k != "source_fingerprint"}
    require(sha256(encode(portable)).hexdigest() == PINS[name], "census drift")
    return report


def check_message(index: int, message: str, plan: dict, private: Path | None) -> str:
    digest = sha256(message.encode()).hexdigest()
    require((plan["i"], plan["a"], plan["sha"]) == (index, "F", digest), "message drift")
    if private is not None:
        uri = (private / f"db{index}F/ledger.sqlite").resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            require(db.execute("pragma integrity_check").fetchall() == [("ok",)], "ledger")
            (request,), = db.execute("select request from trials")
            require(json.loads(request)["input"] == message, "request drift")
    return digest


def messages(context: dict, private: Path | None) -> tuple[dict, list[str]]:
    questions = read_pinned(BASE / "questions.json",
                            "b563bc20a78a698eadd3ca73115b99f1c5d84cc1bdc1b48b79c6c2f3e5e53229")
    plan = read_pinned(BASE.parent / "h15/plan.json",
                       "c911a1c1af98dfe522369d1ab745f8f51f8ba3da1ce9d37c99731ebb8f90bf7f")
    selected = project(context)
    tables = render(selected)
    require(sha256(tables.encode()).hexdigest() == plan["table_sha256"], "changed tables")
    decoded = restore(tables, plan["canonical_sha256"])
    require(encode(decoded) == encode(selected), "loss in tables")
    rows = [r for r in plan["prompts"] if r["a"] == "F"]
    require(len(questions) == len(rows) == 12, "message population")
    digests = [check_message(i, "\n".join((INTRO, q, KEY, GUIDE, tables)), rows[i], private)
               for i, (_, q) in enumerate(questions)]
    return decoded, digests


def population(census: dict, delivery: dict, adapters: dict, lexical: dict):
    def scoped(report):
        return keyed(r for r in report["items"] if r["instance"] in SCOPE
                     and r.get("family", "assignment") == "assignment")

    sites = {(o, s): (role, at) for o in SCOPE
             for s, (family, role, at) in enumerate(census["instances"][o]["sites"])
             if family == "assignment"}
    writes, refused, written = map(scoped, (delivery, adapters, lexical))
    require(writes.keys() == sites.keys(), "missing or extra native assignment")
    require(refused.keys() == {k for k, r in writes.items() if r["status"] == "refused"},
            "refusal partition")
    require(written.keys() == {k for k in refused if sites[k][0] == "body"}, "body partition")
    for key, (role, at) in sites.items():
        row = writes[key]
        if key in refused:
            r = refused[key]
            require((r["role"], r["reason"]) == (role, row["reason"]), "refusal identity")
            if role == "body":
                require(r["status"] == "body_residual" and written[key]["previous"] == r["reason"],
                        "body history")
            else:
                require(role == "actual" and r["status"] == "output_adapter"
                        and r["reason"] == "no_syntax", "adapter role")
        else:
            require(row["status"] == "physical" and role == "body" and row["span"][0] == at
                    and census["files"][at[0]] == FILES[SCOPE[key[0]]], "physical origin")
    return sites, writes, refused, written


def match_ports(observed: dict, crossings: dict) -> dict:
    """Reverse check from each native assignment to eligible direct endpoints."""
    endpoints = defaultdict(list)
    for port, link in crossings.items():
        if link["status"] == "excluded":
            continue
        for role, field in (("writers", "source"), ("readers", "sink")):
            endpoints[role, *link[field]].append(port)
    links = defaultdict(list)
    for (owner, slot), obs in observed.items():
        if "reads" in obs:
            for symbol in obs["reads"]:
                links[owner, slot].extend((p, "readers") for p in endpoints["readers", owner, symbol])
            if obs["target"] is not None:
                links[owner, slot].extend((p, "writers") for p in endpoints["writers", owner, obs["target"]])
    return links


def relations(context: dict, decoded: dict, crossings: dict, observed: dict) -> tuple[dict, set]:
    ports = keyed(context["items"])
    retained = keyed(decoded["items"])
    require(ports.keys() == crossings.keys(), "port population")
    require(retained == {k: v for k, v in ports.items() if v["parent"] in SCOPE}, "port projection")
    expected = match_ports(observed, crossings)
    actual, external = defaultdict(list), set()
    for port, row in ports.items():
        link = crossings[port]
        for field in ("status", "direction", "parent"):
            require(link[field] == row[field], "port identity")
        if link["status"] == "excluded":
            require("writers" not in row and "readers" not in row, "excluded link")
            continue
        for role, field, symbol in (("writers", "source", "producer_symbol"),
                                    ("readers", "sink", "consumer_symbol")):
            owner, _ = link[field]
            require(link[field] == row[symbol] and row[role] == [[owner, s] for s in link[role]],
                    "port references")
            for slot in link[role]:
                if owner in SCOPE:
                    actual[owner, slot].append((port, role))
                elif port in retained:
                    external.add((owner, slot))
    require({k: sorted(v) for k, v in actual.items()} ==
            {k: sorted(v) for k, v in expected.items() if v}, "endpoint mismatch")
    return actual, external


def validate_rows(rows: list) -> None:
    """Frozen regression witnesses. Do not select or repair rows here."""
    index = keyed(rows)
    baseline = {"I": (2, 0, 40, 0), "S": (39, 58, 10, 1), "O": (97, 178, 36, 4)}
    for owner, code in SCOPE.items():
        counts = Counter(r["stage"] for r in rows if r["instance"] == owner)
        stages = ("fact_delivered", "outside_direct_links", "adapter_refused", "body_refused")
        require(tuple(counts[s] for s in stages) == baseline[code], "owner partition")
    require(len(index) == 465, "scope population")
    names = {code: owner for owner, code in SCOPE.items()}
    for code, slot, line, stage in (("O", 826, 543, "fact_delivered"),
                                    ("O", 834, 544, "outside_direct_links"),
                                    ("S", 358, 174, "body_refused"),
                                    ("O", 239, 272, "body_refused"),
                                    ("O", 602, 468, "body_refused"),
                                    ("O", 609, 469, "body_refused"),
                                    ("O", 616, 470, "body_refused")):
        row = index[names[code], slot]
        require((row["at"][1], row["stage"]) == (line, stage), "source witness")


def trace(root: Path, reports: Path, private: Path | None = None) -> dict:
    data = {k: load_report(reports / ("rq-" + k) / "cva6-rv64.json", k) for k in PINS}
    c, context = data["native-census"], data["nba-decisions"]
    require(all(r[k] == c[k] for r in data.values() for k in ("configuration_id", "population_sha256")),
            "foreign population")
    require(c["files"] == context["files"] and c["configuration"]["files"] == context["checksums"],
            "foreign files")
    _, checked = snapshot(reports, root)
    require(checked == context, "context changed")
    compare(data["native-delivery"], context)
    sites, writes, refused, written = population(c, data["native-delivery"], data["native-adapters"],
                                                data["native-written"])
    observed = replay(root, c, writes, refused, written)
    doc, hashes = messages(context, private)
    paths, external = relations(context, doc, keyed(data["native-crossings"]["items"]), observed)
    delivered = keyed(r for group in doc["facts"].values() for r in group.values())
    require(paths.keys() == delivered.keys(), "lost or extra FACT")
    ports, visible = keyed(data["native-ports"]["items"]), keyed(doc["items"])
    rows = []
    for owner in SCOPE:
        chains = data["native-chains"]["items"][owner]
        physical = {s: r for (o, s), r in observed.items() if o == owner and "reads" in r}
        require(chains["reads"] == [[s, r["reads"]] for s, r in physical.items()]
                and chains["targets"] == [[s, r["target"]] for s, r in physical.items()
                                          if r["target"] is not None], "chain mismatch")
        require(context["facts"][owner] == doc["facts"][owner], "fact projection")
        for slot, decision in doc["decisions"][owner].items():
            require(slot in doc["facts"][owner] and decision.get("writes", {}).keys()
                    <= doc["facts"][owner].keys(), "additional decision sites")
    for key, (role, at) in sorted(sites.items()):
        owner, slot = key
        obs = observed[key]
        row = dict(instance=owner, slot=slot, role=role, at=at, native=writes[key]["status"],
                   observation=obs, fact=key in delivered)
        if key in written:
            row.update(stage="body_refused", reason=refused[key]["reason"], lexical=written[key]["status"])
        elif key in refused:
            rec = refused[key]
            port = owner, rec["connection"]
            p = ports[port]
            require(p["port"] == rec["port"] and p["source"] == at and p["direction"] == "Out"
                    and "signal" in p, "adapter connection")
            row.update(stage="adapter_refused", reason=rec["reason"], connection=port[1],
                       port=p["port"], parent=p["parent"], port_visible=port in visible)
        elif key not in delivered:
            row.update(stage="outside_direct_links", span=writes[key]["span"])
        else:
            fact = delivered[key]
            row.update(stage="fact_delivered", span=fact["span"], guard=fact["guard_status"],
                       timing=fact["timing"]["status"], links=sorted(paths[key]),
                       decision=doc["decisions"][owner].get(str(slot), {}).get("status"))
        rows.append(row)
    validate_rows(rows)
    return dict(schema="h16_assignment_trace_v1", configuration_id=c["configuration_id"],
                population_sha256=c["population_sha256"], files=c["files"], inputs=PINS,
                messages=hashes, requests_checked=private is not None, external_facts=sorted(external),
                counts=Counter(r["stage"] for r in rows), rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", type=Path)
    parser.add_argument("root", type=Path)
    parser.add_argument("--private", type=Path, help="Local H16 request ledgers, read only")
    args = parser.parse_args()
    print(encode(trace(args.root, args.reports, args.private)).decode())
