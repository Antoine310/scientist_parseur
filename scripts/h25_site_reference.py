"""Reconcile client messages with H21 occurrences, historical receipts and H24b losses."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

from rtlprep.completeness_reference import digest
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.h22_inputs import PINS as H21


H24B = {
    "cv32e40p": "1903928c0491fab56a955d2aa8113df3e8d26fa5ce60a32c86ba653038a5c83c",
    "cva6-rv64": "bdedeb3162e73b44da1d2c3aed8630e2ec7c44d378cf46bb72239a38f51dc36a",
}


def frozen(path: Path, expected: str) -> dict:
    require(path.stat().st_size <= 64 * 1024**2, "large reference")
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == expected, "changed reference")
    return json.loads(raw)


def expected(folder: Path, stem: str, positions: dict) -> tuple:
    inv = frozen(folder / "561.json", H21[stem][0])
    prior = frozen(folder / "569.json", H24B[stem])
    for key in ("configuration_id", "population_sha256"):
        require(inv[key] == prior[key] == positions[key], "foreign population")
    names = [f["name"] for f in inv["files"]]
    groups = defaultdict(list)
    keys = set()
    negative = {}
    receipts = {}
    for owner, items in positions["items"].items():
        for item in items:
            key = owner, item["slot"]
            require(key not in receipts and type(key[1]) is int, "duplicate position")
            receipts[key] = item
    for owner, slot, family, role, loc, status, *_ in inv["rows"]:
        if family not in ("connection", "element_select", "conversion", "range_select"):
            continue
        key = owner, slot
        require(key not in keys, "duplicate site")
        keys.add(key)
        address = None if loc is None else [names[loc[0]], *loc[1:]]
        item = receipts.pop(key) if family != "connection" else None
        row = [slot, family, role, address, status, item]
        groups[owner].append(row)
        if status.partition("/")[0] in {"refused", "unresolved"}:
            negative[key] = row
    require(not receipts, "orphan conversion")
    lost = set()
    ledger = dict(negative)
    for owner, slot, family, reason, old in prior["syntax"]["negatives"]:
        row = ledger.pop((owner, slot))
        require(row[1] == family and row[4] == reason, "negative drift")
        if old is None:
            lost.add((owner, slot))
    require(not ledger, "incomplete negative reference")
    return inv["configuration_id"], inv["population_sha256"], {
        o: sorted(rows) for o, rows in groups.items()}, negative, lost


def reconcile(groups: dict, received: dict, selected: dict, direct: dict, negative: dict, lost: set) -> dict:
    require(encode(received) == encode(groups), "site identity, reason or receipt changed")
    require(set(selected) == set(groups), "missing instance")
    require(direct.keys() == negative.keys(), "missing exact request")
    recovered = set()
    for owner, rows in selected.items():
        for row in rows:
            key = owner, row[0]
            require(key not in recovered and key in negative and encode(row) == encode(negative[key])
                    and encode(direct[key]) == encode([row]), "wrong filtered answer")
            recovered.add(key)
    require(recovered == negative.keys() and lost <= recovered, "missing refusal")
    flat = [r for rows in received.values() for r in rows]
    return dict(instances=len(groups), sites=len(flat), families=dict(Counter(r[1] for r in flat)),
                position_receipts=sum(r[-1] is not None for r in flat), negatives=len(recovered),
                missing_in_h23=len(lost), recovered_keys=digest(sorted(lost)),
                statuses=dict(Counter(r[4] for r in flat)), answer_sha256=digest(received))
