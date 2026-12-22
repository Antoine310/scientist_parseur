"""Offline cross-check of frozen native delivery and port-context snapshots."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

PINS = {
    "cv32e40p": ("8a328d1b87ae28d7ffa45d5002b7a50fbb3176b97b82a1fc41b23cc86d4ccc3d",
                 "cbd82a8fb1547132930002209a2b7cf8fb4094a85552a1d86bde3de97bc54fb6"),
    "cva6-rv64": ("7ddd209a8ba4ed6cbdbd1bef727757002f71b3a12966be49cd095f589ba76ce0",
                  "a1aa076158681902c1b813cd407981150bace4502a22e2bf98f291651aa335a1"),
}


def read_pinned(path: Path, digest: str) -> dict:
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"snapshot digest mismatch: {path}")
    return json.loads(data)


def site(instance: str, slot: int) -> tuple[str, int]:
    if not isinstance(instance, str) or not instance or type(slot) is not int or slot < 0:
        raise ValueError("invalid identity")
    return instance, slot


def compare(native: dict, context: dict) -> dict:
    if (native["schema"], context["schema"]) != ("native_delivery_v1", "signal_context_v3"):
        raise ValueError("schema mismatch")
    for field in ("configuration_id", "population_sha256", "files", "checksums"):
        if not native[field] or native[field] != context[field]:
            raise ValueError(field)
    writes = {}
    counts = Counter()
    for row in native["items"]:
        if row["family"] == "member_access":
            continue
        if row["family"] != "assignment" or row["status"] not in ("physical", "expanded", "refused"):
            raise ValueError("unknown delivery")
        key = site(row["instance"], row["slot"])
        if key in writes:
            raise ValueError("duplicate assignment")
        writes[key] = row
        counts[row["status"]] += 1

    facts = set()
    for owner, table in context["facts"].items():
        for label, fact in table.items():
            key = site(fact["instance"], fact["slot"])
            if (owner, label) != (key[0], str(key[1])):
                raise ValueError("misplaced fact")
            source = writes.get(key)
            if not source or source["status"] != "physical":
                raise ValueError("no physical source")
            if any(k not in fact or fact[k] != v for k, v in source.items()):
                raise ValueError("changed native field")
            facts.add(key)

    refs = Counter(site(*ref) for port in context["items"]
                   for role in ("writers", "readers") for ref in port.get(role, []))
    if set(refs) != facts:
        raise ValueError("dangling reference or unused fact")
    return dict(assignments=len(writes), physical=counts["physical"], expanded=counts["expanded"],
                refused=counts["refused"], shared=len(facts), physical_only=counts["physical"]-len(facts),
                references=sum(refs.values()), multi_reference=sum(n > 1 for n in refs.values()))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("delivery", type=Path)
    parser.add_argument("decisions", type=Path)
    args = parser.parse_args()
    reports = {}
    for config, (first, second) in PINS.items():
        name = config + ".json"
        reports[config] = compare(read_pinned(args.delivery / name, first),
                                  read_pinned(args.decisions / name, second))
    print(json.dumps(reports, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
