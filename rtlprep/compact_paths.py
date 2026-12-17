"""Reversible, self-contained representation of one trusted port-path page."""
from copy import deepcopy

from .native_delivery import MAX_REPLY
from .native_ledger import require
from .operator_lookup import encode

FORMAT = "port_tables_v1"
LEGEND = ("Zero-based: path ports index ports, links index [via,step] between consecutive ports. "
          "Instance integers index instances, including symbol and site pairs. "
          "Find facts by instance and slot. File entries are [path,SHA256].")


def compact(page):
    require(len(encode(page)) <= MAX_REPLY and "format" not in page, "invalid source page")
    result = deepcopy(page)
    instances, ports, links = {}, {}, {}

    def instance(name):
        require(isinstance(name, str), "instance name")
        return instances.setdefault(name, len(instances))

    for i, row in enumerate(result["ports"]):
        address = row["instance"], row["slot"]
        require(address not in ports, "duplicate port")
        ports[address] = i
        for field in ("instance", "parent"):
            row[field] = instance(row[field])
        for field in ("producer_symbol", "consumer_symbol"):
            if field in row:
                row[field][0] = instance(row[field][0])
    result["facts"] = [dict(w, instance=instance(p)) for p, rows in sorted(result["facts"].items())
                       for _, w in sorted(rows.items())]
    table = []
    for path in result["paths"]:
        path["ports"] = [ports[tuple(address)] for address in path["ports"]]
        via = path.pop("via")
        steps = path["conditions"].pop("steps") if "conditions" in path else [None]*len(via)
        path["links"] = []
        for site, step in zip(via, steps, strict=True):
            site, step = deepcopy((site, step))
            if site is not None:
                site[0] = instance(site[0])
            for alt in (step or {}).get("alternatives", []):
                alt["site"][0] = instance(alt["site"][0])
            pair = [site, step]
            code = encode(pair)
            if code not in links:
                links[code] = len(table)
                table.append(pair)
            path["links"].append(links[code])
    checksums = result.pop("checksums")
    require(set(checksums) == set(result["files"].values()), "unpaired checksums")
    result["files"] = {k: [name, checksums[name]] for k, name in result["files"].items()}
    result.update(format=FORMAT, legend=LEGEND, instances=list(instances), links=table)
    return result


def expand(page):
    """Expand a compact response without access to the snapshot or earlier pages."""
    require(page.get("format") == FORMAT and len(encode(page)) <= MAX_REPLY, "format or budget")
    result = deepcopy(page)
    del result["format"], result["legend"]
    instances, links = result.pop("instances"), result.pop("links")

    def get(table, i):
        require(type(i) is int and 0 <= i < len(table), "invalid reference")
        return table[i]

    def name(i):
        value = get(instances, i)
        require(isinstance(value, str), "invalid instance")
        return value

    keys = []
    for row in result["ports"]:
        for field in ("instance", "parent"):
            row[field] = name(row[field])
        keys.append([row["instance"], row["slot"]])
        for field in ("producer_symbol", "consumer_symbol"):
            if field in row:
                row[field][0] = name(row[field][0])
    facts = {}
    for w in result["facts"]:
        p = w["instance"] = name(w["instance"])
        facts.setdefault(p, {})[str(w["slot"])] = w
    result["facts"] = facts
    for site, step in links:
        if site is not None:
            site[0] = name(site[0])
        for alt in (step or {}).get("alternatives", []):
            alt["site"][0] = name(alt["site"][0])
    require(len(result["paths"]) <= 50, "path count")
    for path in result["paths"]:
        refs = path.pop("links")
        require(1 <= len(path["ports"]) <= 8 and len(refs)+1 == len(path["ports"]), "path length")
        path["ports"] = [get(keys, i) for i in path["ports"]]
        path["via"] = [get(links, i)[0] for i in refs]
        if "conditions" in path:
            path["conditions"]["steps"] = [get(links, i)[1] for i in refs]
    result["checksums"] = dict(result["files"].values())
    result["files"] = {k: pair[0] for k, pair in result["files"].items()}
    require(len(encode(result)) <= MAX_REPLY and encode(compact(result)) == encode(page),
            "noncanonical compact page")
    return result


def present(page, mode):
    require(mode in ("standard", "compact", "auto"), "invalid presentation")
    if mode == "standard":
        return page
    packed = compact(page)
    size = len(encode(packed))
    if mode == "auto" and size >= len(encode(page)):
        return page
    require(size <= MAX_REPLY, "compact budget exceeded")
    return packed
