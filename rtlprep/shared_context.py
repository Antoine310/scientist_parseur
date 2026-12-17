"""Lossless presentation for a bounded bundle of trusted RTLPrep JSON pages."""
from copy import deepcopy
from hashlib import sha256
import re

from .native_delivery import MAX_REPLY
from .native_ledger import require
from .operator_lookup import encode

FORMAT = "shared_context_v1"
LEGEND = ("Every page inherits origin and its group's common fields. Rows are ordered. "
          "Each decision page applies separately to every slot in slots, in order.")
GROUPS = ("paths", "controls", "outputs", "decisions")
ORIGIN = {"configuration_id", "population_sha256", "snapshot_sha256"}
METADATA = {"schema", "scope", "files", "checksums", "file", "checksum",
            "conditions", "legend", "identities", "known", "returned", "page_status",
            "next_offset", "format", "query", "seeds"}
LIMIT = 16 * MAX_REPLY


def shape(obj, keys):
    require(isinstance(obj, dict) and obj.keys() == set(keys), "invalid fields")


def provenance(origin):
    shape(origin, ORIGIN)
    require(all(isinstance(v, str) and re.fullmatch("[0-9a-f]{64}", v)
                for v in origin.values()), "invalid provenance")


def compact(bundle: dict) -> dict:
    shape(bundle, GROUPS)
    source = encode(bundle)
    require(len(source) <= LIMIT, "bundle limit")
    origin = None
    groups = {}
    for name in GROUPS:
        pages = bundle[name]
        require(isinstance(pages, list), "pages")
        keys = METADATA.copy() if len(pages) > 1 else set()
        for page in pages:
            require(isinstance(page, dict) and ORIGIN <= page.keys(), "missing origin")
            require(len(encode(page)) <= MAX_REPLY, "page limit")
            if origin is None:
                origin = {k: page[k] for k in sorted(ORIGIN)}
                provenance(origin)
            require(all(page[k] == origin[k] for k in ORIGIN), "mixed origin")
            keys.intersection_update(page)
        common = {k: pages[0][k] for k in sorted(keys)
                  if all(encode(p[k]) == encode(pages[0][k]) for p in pages[1:])}
        rows = []
        previous = None
        for page in pages:
            body = {k: v for k, v in page.items() if k not in ORIGIN and k not in common}
            if name != "decisions":
                rows.append(body)
                continue
            slot = body.pop("slot", None)
            require(type(slot) is int and slot >= 0, "decision slot")
            signature = encode(body)
            if signature != previous:
                rows.append(dict(page=body, slots=[]))
            rows[-1]["slots"].append(slot)
            previous = signature
        groups[name] = dict(common=common, rows=rows)
    require(origin is not None, "empty bundle")
    result = dict(format=FORMAT, legend=LEGEND, digest=sha256(source).hexdigest(),
                  origin=origin, groups=groups)
    require(len(encode(result)) <= 2*LIMIT, "presentation limit")
    return deepcopy(result)


def expand(data: dict) -> dict:
    shape(data, ("format", "legend", "digest", "origin", "groups"))
    require(data["format"] == FORMAT and data["legend"] == LEGEND, "presentation")
    require(len(encode(data)) <= 2*LIMIT, "presentation limit")
    provenance(data["origin"])
    shape(data["groups"], GROUPS)
    result = {}
    remaining = LIMIT
    for name, group in data["groups"].items():
        shape(group, ("common", "rows"))
        common, rows = group["common"], group["rows"]
        require(isinstance(common, dict) and common.keys() <= METADATA and
                isinstance(rows, list) and (rows or not common), "group")
        base = {**data["origin"], **common}
        result[name] = []
        for row in rows:
            if name == "decisions":
                shape(row, ("slots", "page"))
                slots, page = row["slots"], row["page"]
                require(isinstance(slots, list) and slots and
                        all(type(s) is int and s >= 0 for s in slots), "invalid slots")
                require(isinstance(page, dict) and "slot" not in page, "slot collision")
            else:
                slots, page = [None], row
            require(isinstance(page, dict) and not base.keys() & page.keys(), "collision")
            for slot in slots:
                item = {**base, **page}
                if slot is not None:
                    item["slot"] = slot
                size = len(encode(item))
                remaining -= size
                require(size <= MAX_REPLY and remaining >= 0, "expanded size")
                result[name].append(deepcopy(item))
    source = encode(result)
    require(any(result.values()) and len(source) <= LIMIT and
            sha256(source).hexdigest() == data["digest"], "bundle digest")
    return result
