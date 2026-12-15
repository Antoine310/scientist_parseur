"""Offline native member and write snapshot. No source path accepted by queries."""
from collections import defaultdict
from functools import lru_cache

from .census_query import _load
from .completeness_reference import digest
from .native_baseline import indexed
from .native_ledger import require
from .operator_lookup import encode
from .raw_anchors import lex, source_bytes

SCHEMA = "native_delivery_v1"
MAX_BYTES = 48*1024*1024
MAX_REPLY = 256*1024


def build(root, census, identifiers, members, writes, bodies):
    ids = {k: census[k] for k in ("population_sha256", "configuration_id")}
    require(digest(census["instances"]) == ids["population_sha256"] and
            digest(census["configuration"]) == ids["configuration_id"] and
            sorted(census["configuration"]["files"]) == census["files"], "changed census")
    reports = (identifiers, members, writes, bodies)
    require(all(r[k] == v for r in reports for k, v in ids.items()), "foreign configuration")
    names, recovered, assignments, registers = map(indexed, reports)
    expanded = {}
    for (path, parent), row in registers.items():
        if row["status"] == "expanded":
            for child in row["assignments"]:
                key = path, child["slot"]
                require(key not in expanded and assignments[key]["status"] == child["previous"] != "matched",
                        "write overlap")
                expanded[key] = row, child, parent

    @lru_cache(maxsize=12)
    def physical(i):
        name = census["files"][i]
        tokens, diag = lex(source_bytes(root, name, census["configuration"]["files"][name]))
        require(not diag, "lexical diagnostics")
        return [v[2] for v in tokens.values()], {loc: j for j, loc in enumerate(tokens)}

    rows = []
    for path, block in sorted(census["instances"].items()):
        for slot, (family, _, _) in enumerate(block["sites"]):
            if family not in ("member_access", "assignment"):
                continue
            key = path, slot
            fact = dict(instance=path, slot=slot, family=family)
            rows.append(fact)
            if family == "member_access":
                row = names[key]
                if row["status"] != "matched":
                    delta = recovered.pop(key)
                    require(delta["previous"] == row["status"], "member predecessor")
                    row = delta
                if row["status"] not in ("direct", "macro", "matched"):
                    fact.update(status="refused", reason=row["status"])
                    continue
                fact.update(name=row["name"], use=row["use"], declaration=row["declaration"],
                            status="macro_field" if "call" in row else "field")
                if "call" in row:
                    fact.update(call=row["call"], macro=row["macro"])
                continue
            row = assignments.pop(key)
            if key in expanded:
                body, part, parent = expanded.pop(key)
                words = body["tokens"][part["start"]:part["end"]]
                pivot = part["operator"]-part["start"]
                fact.update(status="expanded", call=body["call"], definition=body["definition"], process=parent)
                checksum = part["tokens_sha256"]
            elif row["status"] == "matched":
                start, end = row["span"]
                stream, index = physical(start[0])
                first = index[tuple(start[1:])]
                words = stream[first:index[tuple(end[1:])]+1]
                pivot = index[tuple(row["location"][1:])]-first
                fact.update(status="physical", span=row["span"])
                checksum = row["tokens_sha256"]
            else:
                fact.update(status="refused", reason=row["status"])
                continue
            require(0 < pivot < len(words)-1 and digest(words) == checksum and words[pivot] in ("=", "<="),
                    "write token mismatch")
            fact.update(lhs=words[:pivot], operator=words[pivot], rhs=words[pivot+1:])
    require(not assignments and not expanded and not recovered, "unconsumed evidence")
    return dict(schema=SCHEMA, **ids, files=census["files"], checksums=census["configuration"]["files"], items=rows)


class Delivery:
    def __init__(self, path, checksum):
        data, actual = _load(path, MAX_BYTES)
        require(actual == checksum and data["schema"] == SCHEMA, "untrusted native snapshot")
        self.data = data
        self.header = dict(snapshot_sha256=actual, configuration_id=data["configuration_id"],
                           population_sha256=data["population_sha256"], scope="syntax_only_no_execution")
        self.by_site = {}
        self.by_family = defaultdict(list)
        for row in data["items"]:
            key = row["instance"], row["slot"]
            require(key not in self.by_site and type(key[1]) is int and key[1] >= 0, "duplicate site")
            self.by_site[key] = row
            self.by_family[row["family"]].append(row)

    def query(self, family, instance=None, slot=None, offset=0, limit=32):
        require(family in ("member_access", "assignment") and type(offset) is int and offset >= 0
                and type(limit) is int and 1 <= limit <= 64, "invalid query")
        if instance is None and slot is None:
            rows = self.by_family[family]
        else:
            require(isinstance(instance, str) and type(slot) is int and slot >= 0 and offset == 0, "invalid site")
            item = self.by_site.get((instance, slot))
            rows = [item] if item and item["family"] == family else []
        page = rows[offset:offset+limit]
        indices = set()
        for row in page:
            for field in ("call", "definition", "use", "declaration"):
                if field in row:
                    indices.add(row[field][0])
            if "span" in row:
                indices.add(row["span"][0][0])
        files = {str(i): self.data["files"][i] for i in sorted(indices)}
        result = dict(self.header, total=len(rows), offset=offset, items=page, files=files,
                      checksums={name: self.data["checksums"][name] for name in files.values()})
        require(len(encode(result)) <= MAX_REPLY, "response budget")
        return result
