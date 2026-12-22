"""Read-only, explicitly scoped evidence pages for a bounded tool-message client."""
from bisect import bisect_left, bisect_right
from hashlib import sha256
import json
from pathlib import Path
import re

from rtlprep.completeness_reference import digest
from rtlprep.native_baseline import BASE, indexed
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode


SCHEMA = "rtlprep_context_v1"
COLUMNS = {
    "text": ["byte_offset", "word", "kind", "line", "column",
             "h23c_or_null[interior,macro_origin,macro_call,directives]"],
    "writes": ["slot", "process", "file", "process_at", "operator_at", "operator",
               "historical_compiler", "first_refusal", "controls", "actions"],
    "detail": ["section", "content"],
    "directory": ["group", "rows"],
    "sites": ["slot", "family", "role", "census_location", "historical", "position_receipt"],
}
SCOPE = {"writes": "syntax_index_only_request_slot", "detail": "syntax_only_requires_all_pages",
         "sites": "historical_status_only", "text": "physical_tokens_only_activity_unknown"}
DEFAULT = 4096


def site_view(history: dict, census: dict, positions: dict) -> dict:
    """Offline join. Never use syntax linkage to override a historical status."""
    files = census["files"]
    require([f["name"] for f in history["files"]] == files, "different files")
    require(history["rows"].keys() == census["instances"].keys(), "different instances")
    for k in ("configuration_id", "population_sha256"):
        require(history[k] == census[k] == positions[k], "different populations")
    receipts = indexed(positions)
    groups = {}
    for owner, instance in census["instances"].items():
        rows = []
        past = history["rows"][owner]
        require(len(instance["sites"]) == len(past), "different site counts")
        for slot, site in enumerate(instance["sites"]):
            family, role, loc = site
            if family not in BASE:
                continue
            require(past[slot][:3] == site, "crossed site")
            status = past[slot][3]
            require(isinstance(status, str) and status, "absent status")
            if loc is not None:
                require(type(loc[0]) is int and 0 <= loc[0] < len(files), "file id")
                loc = [files[loc[0]], *loc[1:]]
            value = receipts.pop((owner, slot), None)
            require((value is None) == (family == "connection"), "missing or extraneous position")
            rows.append([slot, family, role, loc, status, value])
        if rows:
            groups[owner] = rows
    require(not receipts, "orphan position")
    return dict(schema=SCHEMA, view="sites", configuration_id=census["configuration_id"],
                population_sha256=census["population_sha256"], groups=groups)


def tool_message(text: str) -> bytes:
    """Canonical representation for this client, including escaped JSON and call id."""
    return encode(dict(role="tool", tool_call_id="h25", content=text))


def cursor_for(query: dict, start: int) -> str:
    return f"{start}.{digest([query, start])}"


class Context:
    """An operator chooses a single immutable file. No caller-supplied filesystem paths."""

    def __init__(self, path: Path, fingerprint: str):
        require(path.is_file() and path.stat().st_size <= 96*1024**2, "invalid snapshot")
        raw = path.read_bytes()
        require(sha256(raw).hexdigest() == fingerprint, "snapshot mismatch")
        data = json.loads(raw)
        require(data["schema"] == SCHEMA and data["view"] in ("text", "sites", "writes"), "unknown view")
        self.base = dict(snapshot=fingerprint, configuration_id=data["configuration_id"],
                         population_sha256=data["population_sha256"], view=data["view"])
        self.groups = data["groups"]
        self.directory = [[o, len(rows)] for o, rows in sorted(self.groups.items())]
        self.details = data.get("details", {})
        if data["view"] == "writes":
            require(self.details.keys() == self.groups.keys(), "missing instance details")
        self.negatives = {}
        for owner, rows in self.groups.items():
            require(isinstance(owner, str) and owner, "empty key")
            previous = -1
            for row in rows:
                require(len(row) == len(COLUMNS[data["view"]]) and type(row[0]) is int
                        and row[0] > previous, "invalid row order")
                previous = row[0]
            if data["view"] == "writes":
                require(self.details[owner].keys() == {str(r[0]) for r in rows}
                        and all(parts and all(len(part) == 2 for part in parts)
                                for parts in self.details[owner].values()), "invalid detail partition")
            if data["view"] == "text":
                require(all(type(r[3]) is int and r[3] >= 1 for r in rows)
                        and all(a[3] <= b[3] for a, b in zip(rows, rows[1:])), "line order")
            if data["view"] == "sites":
                self.negatives[owner] = [r for r in rows if r[4].startswith(("refused/", "unresolved/"))]

    def read(self, group: str | None = None, key: int | None = None, negatives: bool = False,
             max_bytes: int = DEFAULT, cursor: str | None = None) -> str:
        require(type(max_bytes) is int and 1 <= max_bytes <= 1048576, "byte limit")
        require(type(negatives) is bool and (not negatives or self.base["view"] == "sites"),
                "invalid filter")
        if group is None:
            require(key is None and not negatives, "group required")
            rows = self.directory
            mode = "directory"
        else:
            require(type(group) is str and group in self.groups, "unknown group in this view")
            rows = (self.negatives if negatives else self.groups)[group]
            mode = self.base["view"]
            if key is not None:
                require(type(key) is int and 0 <= key < 2**63, "invalid key")
                field = 3 if mode == "text" else 0
                require(field != 3 or key > 0, "lines start at one")
                rows = rows[bisect_left(rows, key, key=lambda r: r[field]):
                            bisect_right(rows, key, key=lambda r: r[field])]
        query = dict(self.base, group=group, key=key, negatives=negatives, max_bytes=max_bytes)
        scope = SCOPE[self.base["view"]]
        if mode == "writes" and key is not None:
            query["anchor"] = dict(zip(COLUMNS[mode], rows[0], strict=True)) if rows else None
            rows = self.details[group].get(str(key), [])
            mode, scope = "detail", SCOPE["detail"]
        start = 0
        if cursor is not None:
            require(isinstance(cursor, str) and re.fullmatch(r"[1-9][0-9]{0,11}\.[a-f0-9]{64}", cursor),
                    "invalid cursor")
            start = int(cursor.split(".")[0])
            require(start < len(rows) and cursor == cursor_for(query, start), "foreign cursor")
        meta = dict(query, columns=COLUMNS[mode], scope=scope,
                    start=start, total=len(rows))

        def frame(end):
            done = end == len(rows)
            return encode(dict(meta, rows=rows[start:end],
                               cursor=None if done or end == start else cursor_for(query, end),
                               stop="end" if done else "more" if end > start else "budget")).decode()

        # Exact escaped row costs. A terminal frame drops the continuation,
        # so check it separately even if the penultimate candidate did not fit.
        def overhead(stop, token):
            empty = encode(dict(meta, rows=[], cursor=token, stop=stop)).decode()
            return len(tool_message(empty))

        terminal = overhead("end", None)
        continuation = overhead("more", cursor_for(query, 1)) - len("1")
        amount = 0
        end = start
        for index in range(start, len(rows)):
            amount += len(encode(encode(rows[index]).decode())) - 2 + (index > start)
            last = index + 1 == len(rows)
            envelope = terminal if last else continuation + len(str(index + 1))
            if envelope + amount <= max_bytes:
                end = index + 1
            elif index + 2 < len(rows):
                break
        result = frame(end)
        require(len(tool_message(result)) <= max_bytes, "budget below envelope")
        return result


def text_view(readback: dict, extra: dict) -> dict:
    """Attach H23c provenance at byte offsets, never infer which variants executed."""
    records = readback["files"]
    require([entry["file"] for entry in records] == extra["files"]
            and len(set(extra["files"])) == len(records), "file partition")
    pending = {}
    for i, offset, line, col, kind, word, interior, origin, call, directives in extra["rows"]:
        require((i, offset) not in pending, "duplicate provenance")
        pending[i, offset] = ([offset, word, kind, line, col], [interior, origin, call, directives])
    groups = {}
    for i, entry in enumerate(records):
        rows = groups[entry["file"]] = []
        for row in entry["rows"]:
            found = pending.pop((i, row[0]), None)
            require(found is None or encode(found[0]) == encode(row), "conflicting physical token")
            rows.append([*row, None if found is None else found[1]])
    require(not pending, "unattached provenance")
    return dict(schema=SCHEMA, view="text", configuration_id=extra["configuration_id"],
                population_sha256=extra["population_sha256"], groups=groups)
