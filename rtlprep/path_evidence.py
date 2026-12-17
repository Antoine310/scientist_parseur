"""Evaluate source-located witness sequences on delivered path pages only."""
from .compact_paths import expand
from .native_ledger import require


def inspect_pages(pages, ports, writes, sequences, sources, hashes, terminal=None):
    """Match physical witnesses, then require ordered binding within a single path."""
    required = {key for seq in sequences for key in seq}
    require(required <= (ports.keys() | writes.keys()) and not ports.keys() & writes.keys(), "oracle names")
    found, chains = set(), set()
    reader = None
    if terminal is not None:
        require(terminal["status"] == "matched" and terminal["known"] == terminal["returned"] == 1,
                "ambiguous terminal")
        reader, = terminal["items"]
    for payload in pages:
        page = expand(payload) if "format" in payload else payload
        if reader is not None:
            require(all(page[k] == terminal[k] for k in ("snapshot_sha256", "population_sha256", "configuration_id")),
                    "foreign terminal")
            require(all(terminal["checksums"][f] == hashes[f] for f in terminal["files"].values()),
                    "terminal source drift")
        require(all(page["checksums"][f] == hashes[f] for f in page["files"].values()), "source drift")

        def location(point, record=page):
            return record["files"][str(point[0])], point[1]

        nodes, sites = {}, {}
        for row in page["ports"]:
            if not row.get("source"):
                continue
            for key in required & ports.keys():
                file, line, port, signal = ports[key]
                if location(row["source"]) == (file, line) and row["port"] == port:
                    require(row.get("signal") == row["parent"]+"."+signal, "wrong signal")
                    nodes[row["instance"], row["slot"]] = key
                    found.add(key)
        delivered = [(page, None)]
        if reader is not None and any(r == {k: v for k, v in reader.items() if k not in ("writers", "readers")}
                                      for r in page["ports"]):
            delivered.append((terminal, reader["readers"]))
        for response, allowed in delivered:
            for instance, rows in response["facts"].items():
                for slot, w in rows.items():
                    if allowed is not None and [instance, int(slot)] not in allowed:
                        continue
                    require((instance, int(slot)) == (w["instance"], w["slot"]), "site identity")
                    a, b = w["span"]
                    for key in required & writes.keys():
                        file, first, last, lhs, op, guard = writes[key]
                        if location(a, response) != (file, first):
                            continue
                        require(location(b, response) == (file, last) and w["lhs"] == [lhs] and w["operator"] == op,
                                "wrong assignment")
                        text = "".join(line.split("//")[0] for line in sources[file][first-1:last])
                        expected = "".join(text.split()).split(lhs+op, 1)[1].split(";")[0]
                        require("".join(w["rhs"]) == expected, "wrong rhs")
                        if guard:
                            line, side = guard
                            matches = [g for g in w["guards"] if location(g["span"][0], response) == (file, line)]
                            if not matches or w["guard_status"] != "if_view_only":
                                continue
                            require(len(matches) == 1 and matches[0]["arm"] == side and
                                    matches[0]["lines"] == [sources[file][line-1]], "wrong guard")
                        sites[instance, int(slot)] = key
                        found.add(key)
        for path in page["paths"]:
            require(len(path["ports"]) == len(path["via"])+1, "path length")
            sequence = [nodes.get(tuple(path["ports"][0]))]
            for ref, node in zip(path["via"], path["ports"][1:]):
                if ref is not None:
                    sequence.append(sites.get(tuple(ref)))
                sequence.append(nodes.get(tuple(node)))
            for i, wanted in enumerate(sequences):
                if sequence[:len(wanted)] == wanted:
                    chains.add(i)
                elif (len(delivered) == 2 and sequence == wanted[:-1]
                      and path["ports"][-1] == [reader["instance"], reader["slot"]]
                      and any(sites.get(tuple(ref)) == wanted[-1] for ref in reader["readers"])):
                    chains.add(i)
    missing = sorted(required-found)
    absent = [i for i in range(len(sequences)) if i not in chains]
    return dict(required=sorted(required), missing=missing, unbound=absent, complete=not missing and not absent)
