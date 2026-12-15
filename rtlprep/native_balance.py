"""Orthogonal evidence profiles over immutable native family denominators."""
from collections import Counter, defaultdict

from .completeness_reference import digest
from .native_baseline import percent
from .native_ledger import keyed, require


def partition(keys: set, values: dict) -> dict:
    require(keys == values.keys(), "changed partition")
    groups = defaultdict(list)
    for key in sorted(keys):
        groups[values[key]].append(key)
    return dict(total=len(keys), statuses={
        status: dict(count=len(group), percent=percent(len(group), len(keys)), slots_sha256=digest(group))
        for status, group in groups.items()})


def balance(census, baseline, delivery, adapters, crossings):
    ids = {k: census[k] for k in ("configuration_id", "population_sha256")}
    require(digest(census["instances"]) == ids["population_sha256"] and
            digest(census["configuration"]) == ids["configuration_id"], "changed census")
    reports = dict(baseline=baseline, delivery=delivery, adapters=adapters, crossings=crossings)
    require(all(r[k] == v for r in reports.values() for k, v in ids.items()), "foreign configuration")
    groups, roles = defaultdict(set), {}
    for path, block in census["instances"].items():
        for i, (family, role, _) in enumerate(block["sites"]):
            groups[family].add((path, i))
            roles[path, i] = role
    require(len(roles) == census["total"] == baseline["total"] and
            {k: len(v) for k, v in groups.items()} == census["families"] and
            groups.keys() == baseline["families"].keys(), "changed denominator")
    profiles = {}
    for family, keys in groups.items():
        old = baseline["families"][family]
        require(old["total"] == len(keys) == sum(v["count"] for v in old["statuses"].values())
                and all(v["percent"] == percent(v["count"], len(keys)) for v in old["statuses"].values()),
                "changed baseline")
        profiles[family] = dict(historical=old, delivery=None, crossing=None)

    delivered, refused, ports = (keyed(r["items"]) for r in (delivery, adapters, crossings))
    require(delivered.keys() == groups["member_access"] | groups["assignment"], "delivery keys")
    for family, statuses in (("assignment", {"physical", "expanded", "refused"}),
                             ("member_access", {"field", "macro_field"})):
        values = {k: row["status"] for k, row in delivered.items() if row["family"] == family}
        require(set(values.values()) <= statuses, "unexpected status")
        profiles[family]["delivery"] = partition(groups[family], values)
    assignments = groups["assignment"]
    subset = {k for k in assignments if roles[k] == "body"}
    profiles["assignment"]["body_delivery"] = partition(subset, {k: delivered[k]["status"] for k in subset})
    rejected = {k for k in assignments if delivered[k]["status"] == "refused"}
    profiles["assignment"]["refusal_roles"] = partition(rejected, {k: r["status"] for k, r in refused.items()})
    require(all(r["role"] == roles[k] and r["reason"] == delivered[k]["reason"]
                for k, r in refused.items()), "changed refusal")
    historical = Counter("matched" if delivered[k]["status"] == "physical" else
                         "nonphysical_bounds" if delivered[k]["status"] == "expanded"
                         else refused[k]["reason"] for k in assignments)
    require(historical == {s: v["count"] for s, v in baseline["families"]["assignment"]["statuses"].items()},
            "historical assignment mismatch")
    profiles["connection"]["crossing"] = partition(groups["connection"], {k: r["status"] for k, r in ports.items()})
    return dict(schema="native_balance_v1", **ids, total=len(roles), families=profiles,
                inputs={k: digest(v) for k, v in reports.items()})
