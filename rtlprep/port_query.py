"""Restrict a ports/1 projection by exact occurrence, without dropping refusals."""
from rtlprep.native_ledger import require
from rtlprep.representation import project


def restrict(doc, targets):
    require(doc["schema"] == "ports/1" and targets and
            all(isinstance(t, (list, tuple)) and len(t) == 2 and
                all(isinstance(s, str) and s for s in t) for t in targets), "port query")
    wanted = set(map(tuple, targets))
    require(len(wanted) == len(targets), "duplicate target")
    rows = [r for r in doc["records"] if (r["instance"], r["port"]) in wanted]
    require(len(rows) == len(wanted), "unresolved port population")
    return project(doc["scope"], rows)


def ascend(items, path, port, depth):
    """Follow direct inputs only, joining adjacent elaborated symbol identities."""
    require(type(depth) is int and 1 <= depth <= 64, "route depth")
    index = {}
    for item in items:
        index.setdefault((item["instance"], item["port"]), []).append(item)
    steps = []
    visited = set()

    def stop(reason):
        return dict(steps=steps, stop=reason)

    for _ in range(depth):
        if path in visited:
            return stop("cycle")
        visited.add(path)
        matches = index.get((path, port), [])
        if len(matches) != 1:
            return stop("ambiguous" if matches else "unresolved")
        row = matches[0]
        if row.get("refusal"):
            return stop(row["refusal"])
        if row["direction"] != "In" or row["flow"] != "parent_to_child":
            return stop("unsupported_flow")
        src, dst = row.get("producer_symbol"), row.get("consumer_symbol")
        parent = row["parent"]
        if not (src and dst and src[0] == parent and dst[0] == path
                and path.startswith(parent+".") and row["signal"].rpartition(".")[0] == parent):
            return stop("unqualified_endpoint")
        if steps and steps[-1]["producer_symbol"] != dst:
            return stop("symbol_mismatch")
        steps.append(row)
        path, port = parent, row["signal"].split(".")[-1]
    return stop("depth_reached")
