"""Standard-library-only consumer of serialized H22/H23 data. No expected answers."""


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def blocks(records: list) -> dict:
    answers, actions = [], []
    processes, keys = set(), set()
    for block in records:
        owner, proc, f = block["instance"], block["slot"], block["file"]
        check((owner, proc) not in processes and block["status"] == "indexed", "process")
        processes.add((owner, proc))
        tokens = block["tokens"]
        words = [token[2] for token in tokens]
        points = [[f, line, col] for line, col, _ in tokens]
        check(words[0] == "always_comb" and points[0] == block["at"], "origin")

        def span(bounds):
            a, b = bounds
            check(type(a) is type(b) is int and 0 <= a < b <= len(words), "range")
            return words[a:b]

        frames = []
        for frame in block["frames"]:
            header = span(frame["header"])
            labels = [span(pair) for pair in frame["labels"]]
            if frame["kind"] == "CaseStatement":
                roles = {f"label{i}" for i in range(len(labels))}
            elif frame["kind"] == "ConditionalStatement":
                roles = {"then", "else"}
            else:
                check(frame["kind"] == "ForLoopStatement", "control")
                roles = {"init", "step", "body"}
            frames.append((roles, points[frame["header"][0]], header, labels))

        def controls(steps):
            route = []
            previous = -1
            for index, role in steps:
                check(type(index) is int and previous < index < len(frames), "control order")
                valid, location, head, labels = frames[index]
                check(role in valid, "unknown arm")
                route.append([location, role, head, labels])
                previous = index
            return route

        slots = block["slots"]
        check(slots and set(map(str, slots)) == set(block["writes"]), "write partition")
        for slot in slots:
            check(type(slot) is int and (owner, slot) not in keys, "duplicate write")
            keys.add((owner, slot))
            row = block["writes"][str(slot)]
            i = row["operator"]
            lhs, rhs = span([row["start"], i]), span([i+1, row["stop"]])
            answers.append([owner, slot, proc, points[i], lhs, words[i], rhs, controls(row["path"])])
        for act in block["actions"]:
            text = span(act["span"])
            actions.append([owner, proc, act["kind"], points[act["span"][0]], text, controls(act["path"])])
    return dict(rows=answers, actions=actions)


def context(req: dict) -> dict:
    nodes, tokens = req["nodes"], req["tokens"]
    parents, declarations, owners = [], {}, {}
    # Preorder propagates the closest declaration from parent to child.
    for i, (_, parent, start, end) in enumerate(nodes):
        check(type(start) is type(end) is int and 0 <= start <= end <= len(tokens), "extent")
        if parent is None:
            parents.append(None)
            continue
        check(type(parent) is int and 0 <= parent < i, "parent ordinal")
        kind, _, lo, hi = nodes[parent]
        check(lo <= start <= end <= hi, "parent range")
        parents.append(parent if kind.endswith("Declaration") else parents[parent])

    def bind(target):
        check(type(target) is int and -2 <= target < len(nodes), "link")
        if target < 0:
            return [target, None, None]
        enclosing = parents[target]
        if enclosing is not None and str(enclosing) not in declarations:
            kind, _, lo, hi = nodes[enclosing]
            declarations[str(enclosing)] = [kind, [t[1] for t in tokens[lo:hi]]]
        return [target, nodes[target][0], enclosing]

    check(req["instances"].keys() == req["links"].keys() == req["outside"].keys(), "missing instance")
    for group in ("implicit", "names"):
        check(req[group].keys() <= req["instances"].keys(), "foreign owner")
    for owner, instance in req["instances"].items():
        rows, other = [], []
        implicit = dict(req["implicit"].get(owner, {}))
        names = dict(req["names"].get(owner, {}))
        for slot, (site, link) in enumerate(zip(instance["sites"], req["links"][owner], strict=True)):
            fact = implicit.pop(str(slot), None)
            if fact is not None:
                check(link == -2 and fact["identity"][0] == site[0], "implicit link")
            rows.append([*site, *bind(link), fact])
        for slot, (kind, role, link) in enumerate(req["outside"][owner]):
            name = names.pop(str(slot), None)
            if name is not None:
                check(link == -2 and kind == "NamedValue", "symbol link")
            other.append([kind, role, *bind(link), name])
        check(not names and not implicit, "orphan identity")
        owners[owner] = [instance["module"], rows, other]
    macros = [[i, kind, text, orig, call] for i, (kind, text, src, orig, call)
              in enumerate(tokens) if src == "macro"]
    return dict(owners=owners, declarations=declarations, macros=macros)


def status(family, evidence):
    if family == "connection":
        if "residual" in evidence:
            item = evidence["residual"]
            return "unresolved/"+item["reason"] if item["status"] == "unresolved" else item["status"]
        if "slices" in evidence:
            return "slice" if "refusal" not in evidence["slices"] else None
        return "direct" if "ports" in evidence and "refusal" not in evidence["ports"] else None
    if "domains" in evidence:
        item = evidence["domains"]
        return "refused/"+item["reason"] if item["status"] == "refused" else item["status"]
    if "positions" in evidence:
        item = evidence["positions"]
        if item.get("refusal") == "unresolved":
            return None
        return "refused/"+item["refusal"] if "refusal" in item else "fixed"
    return None


def records(req: dict) -> dict:
    # The historical mode uses an additional table. Never infer a successful
    # mapping from a mere link or from absence of a refusal.
    assisted = "history" in req
    groups = req["instances"]
    if assisted:
        check(req["history"].keys() == groups.keys() and req["positions"].keys() <= groups.keys(),
              "history owners")
    else:
        for owner, items in req["supplement"].items():
            check(owner in groups, "unknown receipt owner")
            limit = len(groups[owner]["sites"])
            for index in items:
                check(str(int(index)) == index and 0 <= int(index) < limit, "unknown receipt slot")
    result = {}
    for owner, instance in groups.items():
        answers = []
        if assisted:
            past = req["history"][owner]
            check(len(past) == len(instance["sites"]), "ordinal count")
            table = req["positions"].get(owner, [])
            positions = {r["slot"]: r for r in table}
            check(len(positions) == len(table), "repeated position")
        for slot, site in enumerate(instance["sites"]):
            family = site[0]
            if family not in ("connection", "conversion", "element_select", "range_select"):
                continue
            if assisted:
                check(past[slot][:3] == site, "crossed history")
                state = past[slot][3]
                value = None if family == "connection" else positions.pop(slot)
            else:
                data = req["supplement"].get(owner, {}).get(str(slot), {})
                check(all(row["slot"] == slot and row.get("instance", owner) == owner
                          for row in data.values()), "crossed receipt")
                state = status(family, data)
                value = data.get("positions")
            answers.append([slot, family, state, value if family == "conversion" else None])
        if assisted:
            check(not positions, "unused position")
        result[owner] = answers
    return result


def read(request: dict) -> dict:
    if request["query"] == "blocks":
        return blocks(request["blocks"])
    if request["query"] == "context":
        return context(request)
    check(request["query"] == "records", "query")
    return records(request)
