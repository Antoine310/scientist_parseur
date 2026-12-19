"""Per-key field presence and missing control paths; no functional promotion."""
from collections import Counter, defaultdict

from .completeness_reference import digest
from .native_baseline import indexed
from .native_ledger import require, keyed

# Keep conditional fields distinct. A field in one profile need not be required in another.
VIEWS = ("delivery processes adapters crossings ports positions slices domains residual "
         "operators writes branches identifiers constructs macro bodies members nba-decisions written").split()
FIELDS = {"physical": {"lhs", "operator", "rhs", "span"},
          "expanded": {"lhs", "operator", "rhs", "call", "definition", "process"},
          "field": {"name", "use", "declaration"},
          "macro_field": {"name", "use", "declaration", "call", "macro"},
          "refused": {"reason"}}


def profile_fields(views: dict, sites: dict) -> tuple:
    """Intern the set of fields observable for a site, keeping the view names."""
    by_key, lookup, patterns = defaultdict(list), {}, []
    for view in VIEWS:
        obj = views[view]
        rows = indexed(obj) if isinstance(obj["items"], dict) else keyed(obj["items"])
        for key in sorted(rows):
            require(key in sites, "foreign field key")
            row = rows[key]
            present = sorted(k for k in row if k not in ("slot", "instance") and row[k] is not None)
            nulls = sorted(k for k in row if row[k] is None)
            signature = (view, tuple(present), tuple(nulls), row.get("status"), row.get("refusal"))
            if signature not in lookup:
                lookup[signature] = len(patterns)
                patterns.append(dict(view=view, present=present, nulls=nulls,
                                     status=row.get("status"), refusal=row.get("refusal")))
            by_key[key].append(lookup[signature])
    require(by_key.keys() == sites.keys(), "missing field key")
    return patterns, by_key


def joins(views: dict, snapshot: dict, controls: dict, sites: dict) -> tuple:
    """Check all #401 keys and both sides of each write/process link."""
    direct = keyed(views["delivery"]["items"])
    require(direct.keys() == {k for k, r in sites.items() if r[0] in ("assignment", "member_access")},
            "delivery partition")
    paths = {(o, s): (state, reason) for o, s, state, reason in controls["rows"]}
    require(len(paths) == len(controls["rows"]) and
            paths.keys() == {k for k, r in sites.items() if r[0] == "assignment"}, "path partition")
    procs = keyed(snapshot["processes"])
    blocks = {(o, s): (kind, state) for o, s, kind, state in controls["blocks"]}
    require(len(blocks) == len(controls["blocks"]) and
            blocks.keys() == procs.keys() == {k for k, r in sites.items() if r[0] == "process"},
            "process partition")
    owner, missing = {}, []
    alt, adapters = keyed(views["written"]["items"]), keyed(views["adapters"]["items"])
    require(adapters.keys() == {k for k in paths if direct[k]["status"] == "refused"}
            and alt.keys() == {k for k, r in adapters.items() if r["status"] == "body_residual"},
            "alternative partition")
    for key, row in direct.items():
        state, family = row["status"], sites[key][0]
        require(row["family"] == family and state in FIELDS and
                row.keys() == FIELDS[state] | {"family", "instance", "slot", "status"}
                and all(row[k] is not None for k in FIELDS[state]), "missing delivery field")
        if family == "member_access":
            require(state in ("field", "macro_field", "refused"), "wrong member status")
            continue
        path, why = paths[key]
        if state == "physical":
            require(path in ("guarded", "process_only", "continuous", "partial", "unresolved", "unconfirmed"),
                    "physical status")
        else:
            require(state in ("expanded", "refused") and path == state and why == row.get("reason"),
                    "promoted delivery")
        if key in alt:
            require(alt[key]["previous"] == row["reason"], "wrong alternative")
    for (o, p), proc in sorted(procs.items()):
        complete = bool(proc["writes"])
        for s in proc["writes"]:
            key = o, s
            require(key in paths and key not in owner, "orphan or duplicate assignment")
            owner[key] = p
            state, reason = paths[key]
            if state not in ("guarded", "process_only"):
                complete = False
                if proc["kind"] == "AlwaysComb":
                    other = alt[key]["status"] if key in alt else direct[key]["status"]
                    missing.append([o, p, s, state, reason, other])
        verdict = "all_paths" if complete else ("incomplete" if proc["writes"] else "empty")
        require(blocks[o, p] == (proc["kind"], verdict), "changed process result")
    links = {}
    for o, group in views["processes"]["relations"].items():
        for s, parent in group:
            key = o, s
            require(key not in links and (parent is None or (o, parent) in procs), "bad parent link")
            links[key] = parent
    require(links.keys() == {k for k, r in sites.items()
                            if r[0] in ("assignment", "signal_event", "implicit_event")}, "missing link")
    for key, (state, _) in paths.items():
        require(links[key] == owner.get(key), "process membership")
        if state in ("guarded", "process_only", "continuous"):
            require((key in owner) == (state != "continuous"), "unbound path")
    owner = links
    return direct, paths, procs, owner, sorted(missing, key=lambda x: (x[0], x[2]))


def catalogue(views: dict, inventory: dict, snapshot: dict, controls: dict) -> dict:
    ref = views["census"]
    ids = {k: ref[k] for k in ("configuration_id", "population_sha256")}
    require(all(v[k] == val for v in [inventory, snapshot, controls, *(views[t] for t in VIEWS)]
                for k, val in ids.items()), "foreign context")
    require(digest(ref["instances"]) == ids["population_sha256"] and
            digest(ref["configuration"]) == ids["configuration_id"] and
            snapshot["delivery_sha256"] == digest(views["delivery"]) and
            controls["snapshot_sha256"] == digest(snapshot), "changed inputs")
    sites = {(o, s): r for o, obj in ref["instances"].items() for s, r in enumerate(obj["sites"])}
    require(len(sites) == len(inventory["rows"]) == ref["total"] and
            digest(inventory["rows"]) == inventory["rows_sha256"], "inventory mismatch")
    profiles, evidence = profile_fields(views, sites)
    direct, paths, procs, owners, missing = joins(views, snapshot, controls, sites)
    rows, counts = defaultdict(list), defaultdict(Counter)
    for o, s, family, role, at, historical, anchor, receipt in inventory["rows"]:
        key = o, s
        require(type(s) is int and s == len(rows[o]) and sites.get(key) == [family, role, at], "site mismatch")
        if key in direct:
            state = direct[key]["status"]
        elif receipt == "none":
            state = "outside_401"
        else:
            state = "outside_401_with_replay"
        counts[family][state] += 1
        path, reason = paths.get(key, (None, None))
        proc = procs.get(key, {})
        rows[o].append([family, role, at, historical, anchor, receipt, evidence[key], state,
                        owners.get(key), path, reason, proc.get("compiler"), proc.get("first_refusal")])
    require({k: sum(v.values()) for k, v in counts.items()} == ref["families"], "family totals")
    return dict(schema="field_gaps_v1", **ids, profiles=profiles,
                columns=["family", "role", "location", "historical", "anchor", "receipt", "profiles",
                         "delivery", "process_slot", "control", "limit", "compiler", "compiler_limit"],
                rows=dict(rows), counts=dict(counts), missing=missing)
