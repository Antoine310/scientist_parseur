"""Cross-tabulate native evidence and physical replay without inferring semantics."""
from collections import Counter, defaultdict
from pathlib import Path

from .completeness_reference import digest
from .native_balance import partition
from .native_baseline import BASE, indexed
from .native_constructs import FAMILIES as CONSTRUCTS
from .native_fidelity import SCOPES
from .native_identifiers import FAMILIES as IDENTIFIERS
from .native_ledger import keyed, require
from .raw_anchors import lex, source_bytes

SOURCES = dict(SCOPES, constructs=CONSTRUCTS, identifiers=IDENTIFIERS)


def _special(sites: dict, views: dict) -> dict:
    """Recover the four non-lexical partitions and check their published key seals."""
    positions = indexed(views["positions"])
    ports, slices, residual, domains = (keyed(views[name]["items"])
                                        for name in ("ports", "slices", "residual", "domains"))
    result = {}
    groups = defaultdict(lambda: defaultdict(list))
    for key in sorted(sites):
        family = sites[key][0]
        if family not in BASE:
            continue
        if key in residual:
            row = residual[key]
            status = row["status"]
            if status == "unresolved":
                status += "/" + row["reason"]
        elif key in slices:
            status = "slice"
        elif key in ports:
            status = "direct"
        elif key in domains:
            row = domains[key]
            status = row["status"]
            if status == "refused":
                status += "/" + row["reason"]
        else:
            row = positions[key]
            status = "refused/" + row["refusal"] if "refusal" in row else "fixed"
        groups[family][status].append(key)
        result[key] = status
    for family, outcomes in groups.items():
        sealed = {s: dict(count=len(seq), slots_sha256=digest(seq)) for s, seq in outcomes.items()}
        require(sealed == views["ledger"]["families"][family], "changed non-lexical partition")
    return result


def historical(sites: dict, views: dict) -> tuple[dict, dict]:
    """Recover one #398 outcome per key, keeping the narrower receipt separately."""
    status = _special(sites, views)
    replay = {}
    for view, families in SOURCES.items():
        rows = indexed(views[view])
        require(rows.keys() == {k for k, (f, _, _) in sites.items() if f in families},
                "receipt missing or foreign")
        for key, row in rows.items():
            require(key not in status, "overlapping family")
            status[key] = row["status"]
            if row["status"] == "matched":
                replay[key] = view, row
    for key, row in indexed(views["macro"]).items():
        require(status[key] == row["previous"], "wrong macro predecessor")
        if row["status"] == "matched":
            status[key] = "assertion_span"
            replay[key] = "assertions", row
        elif row["status"] in ("header", "explicit", "default"):
            status[key] = "macro_" + row["status"]
    require(status.keys() == sites.keys(), "missing family")
    counts = defaultdict(Counter)
    for key, value in status.items():
        counts[sites[key][0]][value] += 1
    old = views["baseline"]["families"]
    require(old.keys() == counts.keys(), "historical families")
    for f, cnt in counts.items():
        require(cnt == {s: rec["count"] for s, rec in old[f]["statuses"].items()},
                "historical outcomes")
    return status, replay


def _requests(receipts: dict) -> dict:
    files = defaultdict(list)
    for view, row in receipts.values():
        if view == "identifiers":
            for field in ("declaration", "use", "dot"):
                if field in row:
                    loc = row[field]
                    files[loc[0]].append((loc, "." if field == "dot" else row["name"]))
        elif view == "operators":
            files[row["location"][0]].append((row["location"], row["token"]))
        else:
            files[row["span"][0][0]].append((row["span"][0], row))
    return files


def footprint(file_id: int, tokens: dict, requests: list, pointed: set) -> dict:
    """Deduplicate raw positions. A parent range gives no separate credit to children."""
    offsets = {loc: i for i, loc in enumerate(tokens)}
    stream = [value[2] for value in tokens.values()]
    spans, fields = set(), set()
    for start, receipt in requests:
        require(start[0] == file_id and tuple(start[1:]) in offsets, "missing start")
        i = offsets[tuple(start[1:])]
        if isinstance(receipt, str):
            require(stream[i] == receipt, "raw token mismatch")
            fields.add(i)
        else:
            a, end = receipt["span"]
            require(a == start and end[0] == file_id and tuple(end[1:]) in offsets, "invalid span")
            stop = offsets[tuple(end[1:])] + 1
            require(0 < stop-i == receipt["tokens"] and digest(stream[i:stop]) == receipt["tokens_sha256"],
                    "raw sequence mismatch")
            spans.update(range(i, stop))
    anchors = {offsets[item] for item in pointed if item in offsets}
    # Each bit records one independent witness. Zero includes inactive source.
    mask = [(1 if i in spans else 0) | (2 if i in fields else 0) | (4 if i in anchors else 0)
            for i in range(len(stream))]
    return dict(tokens=len(stream), spans=len(spans), fields=len(fields), anchors=len(anchors),
                span_or_field=len(spans | fields), mask_counts=dict(Counter(map(str, mask))),
                mask="".join(map(str, mask)), mask_sha256=digest(mask))


def audit(root: Path, views: dict, reference: dict) -> dict:
    ref = views["census"]
    ids = {k: ref[k] for k in ("configuration_id", "population_sha256")}
    require(all(v[k] == val for v in [reference, *views.values()] for k, val in ids.items()),
            "foreign configuration")
    require(digest(ref["configuration"]) == ids["configuration_id"]
            and digest(ref["instances"]) == ids["population_sha256"], "changed census")
    sites = {(o, s): item for o, block in ref["instances"].items() for s, item in enumerate(block["sites"])}
    require(len(sites) == ref["total"] == reference["elaborated"]["sites"]
            and Counter(x[0] for x in sites.values()) == reference["families"] == ref["families"],
            "population changed")
    statuses, receipts = historical(sites, views)
    requests = _requests(receipts)
    hits, anchors = defaultdict(list), {}
    for key, (_, _, loc) in sites.items():
        if loc is None:
            anchors[key] = "unanchored"
        else:
            hits[loc[0]].append((key, tuple(loc[1:])))
    files = []
    require(ref["files"] == sorted(ref["configuration"]["files"]) ==
            [r["name"] for r in reference["files"]], "file inventory")
    for idx, name in enumerate(ref["files"]):
        source = reference["files"][idx]
        require(source["sha256"] == ref["configuration"]["files"][name], "checksum drift")
        tokens, diag = lex(source_bytes(root, name, source["sha256"]))
        require(not diag and digest(list(tokens.items())) == source["tokens_sha256"], "token inventory")
        group = hits.pop(idx, [])
        local = Counter((k[0], sites[k][0], loc) for k, loc in group)
        for key, loc in group:
            anchors[key] = ("not_token_start" if loc not in tokens else
                            "collision" if local[key[0], sites[key][0], loc] > 1 else "unique_in_instance_family")
        report = footprint(idx, tokens, requests.pop(idx, []), {loc for _, loc in group})
        require(report["tokens"] == source["tokens"]
                and report["anchors"] == views["anchors"]["files"][idx]["pointed"], "file totals")
        files.append(dict(name=name, **report))
    require(not hits and not requests and sum(v["tokens"] for v in files) == reference["tokens"],
            "unaccounted file")

    groups = defaultdict(dict)
    rows = []
    for key in sorted(sites):
        family, role, loc = sites[key]
        source = receipts[key][0] if key in receipts else "none"
        groups[family][key] = source
        rows.append([*key, family, role, loc, statuses[key], anchors[key], source])
    families = {}
    for family, values in groups.items():
        require(Counter(anchors[key] for key in values) == views["anchors"]["families"][family],
                "anchor classes")
        families[family] = dict(historical=views["baseline"]["families"][family],
                                replay=partition(set(values), values))
    return dict(schema="rtl_conservation_v1", **ids, families=families, files=files,
                reference_sha256=digest(reference), outside_family=reference["elaborated"]["outside_family"],
                columns=["instance", "slot", "family", "role", "location", "historical", "anchor", "receipt"],
                rows_sha256=digest(rows), rows=rows)
