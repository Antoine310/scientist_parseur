"""Reconcile disjoint native views, without assigning a global coverage score."""
from collections import Counter, defaultdict

from .completeness_reference import digest

POSITION = {"conversion", "element_select", "range_select"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def keyed(rows):
    index = {}
    for row in rows:
        key = row["instance"], row["slot"]
        require(type(key[1]) is int and key not in index, "invalid or duplicate slot")
        index[key] = row
    return index


def ledger(census, ports, positions, slices, domains, packages, residual, types):
    identity = {k: census[k] for k in ("configuration_id", "population_sha256")}
    require(digest(census["instances"]) == identity["population_sha256"]
            and digest(census["configuration"]) == identity["configuration_id"], "changed census")
    reports = dict(ports=ports, positions=positions, slices=slices, domains=domains,
                   packages=packages, residual=residual, types=types)
    for data in reports.values():
        require(all(data[k] == v for k, v in identity.items()), "foreign report")
    ports, slices, residual, domains = (keyed(r["items"]) for r in (ports, slices, residual, domains))
    positions = keyed(dict(row, instance=path) for path, rows in positions["items"].items() for row in rows)
    sites = {(path, i): row[0] for path, block in census["instances"].items()
             for i, row in enumerate(block["sites"])}
    require(len(sites) == census["total"] and Counter(sites.values()) == census["families"], "family counts")
    require(ports.keys() == {k for k, f in sites.items() if f == "connection"}, "port partition")
    require(positions.keys() == {k for k, f in sites.items() if f in POSITION}, "position partition")
    require(slices.keys() == {k for k, r in ports.items() if "refusal" in r}, "slice partition")
    require(residual.keys() == {k for k, r in slices.items() if "refusal" in r}, "residual partition")
    require(domains.keys() == {k for k, r in positions.items() if r.get("refusal") == "unresolved"},
            "domain partition")
    groups = defaultdict(lambda: defaultdict(list))
    for key, family in sorted(sites.items()):
        status = "outside_two_contracts"
        if key in ports:
            row = ports[key]
            require(("signal" in row) != ("refusal" in row), "ambiguous port")
            status = "direct"
            if key in slices:
                part = slices[key]
                require(part["previous"] == row["refusal"] and ("signal" in part) != ("refusal" in part),
                        "changed slice")
                status = "slice"
                if key in residual:
                    rem = residual[key]
                    status = rem["status"]
                    require(rem["previous"] == part["refusal"] and status in {
                        "equivalent_bits", "fill", "output_without_expression", "unresolved"}, "changed residual")
                    if status == "unresolved":
                        status += "/" + rem["reason"]
        elif key in positions:
            pos = positions[key]
            field = "mode" if family == "conversion" else "offset"
            require((field in pos) != ("refusal" in pos), "ambiguous position")
            status = "fixed" if field in pos else "refused/" + pos["refusal"]
            if key in domains:
                dom = domains[key]
                status = dom["status"]
                require(status in ("literal", "conditional", "refused"), "domain status")
                if status == "refused":
                    status += "/" + dom["reason"]
        groups[family][status].append(key)
    families = {f: {s: dict(count=len(keys), slots_sha256=digest(keys)) for s, keys in by_status.items()}
                for f, by_status in groups.items()}
    decl = packages["declarations"]
    aliases = {k for k, d in decl.items() if d["kind"] == "TypeAlias"}
    require(aliases <= types["types"].keys(), "missing alias")
    return dict(schema="native_ledger_v1", **identity, total=len(sites), families=families,
                input_sha256={k: digest(v) for k, v in reports.items()},
                package_units=dict(uses=len(packages["uses"]), declarations=len(decl),
                                   aliases=len(aliases), extra_types=len(types["types"].keys()-aliases)))
