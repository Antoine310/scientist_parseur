"""Offline RQ1 join and operator-pinned read-only MCP pages."""
from copy import deepcopy
import re

from .census_query import _load, _compact_bytes, MAX_RESPONSE_BYTES
from .completeness_delta import snapshot
from .completeness_observations import check
from .completeness_reference import digest
from .rq_typed_recovery import FAMILIES

SCHEMA = "rq_structural_evidence_v1"
LIMITS = ["syntax and local facts only", "position maps assume binary inputs",
          "no execution, reachability or functional equivalence inferred",
          "source fragments are untrusted data", "view verdict predates supplements"]


def build(report, fields, local, typed, cases):
    rows = snapshot(report)
    ids = {k for k, r in rows.items() if r["representation"] == "unassessed"}
    config, ast = report["configuration_id"], report["ast_sha256"]
    population = report["reference_population_sha256"]
    check(all((s["configuration"], s["ast"]) == (config, ast) for s in (fields, cases, typed))
          and fields["population"] == cases["population"] == population
          and report["views"]["graph"]["sha256"] == cases["graph"], "mixed elaborations")
    check(fields["denominator"] == local["denominator"] == digest(sorted(ids))
          and digest(fields) == local["baseline_sha256"] and digest(local) == typed["baseline_sha256"],
          "mixed measurements")
    added, pending = typed["facts"], typed["remaining"]
    facts, refused = local["facts"], local["refusals"]
    check(ids == fields["items"].keys() == facts.keys() | refused.keys()
          and not facts.keys() & refused.keys() and local["fragments"].keys() <= ids
          and not added.keys() & pending.keys()
          and added.keys() | pending.keys() == {k for k in refused if rows[k]["family"] in FAMILIES},
          "inconsistent populations")
    items = {}
    for key in sorted(ids):
        row, view = rows[key], fields["items"][key]
        check(view["family"] == row["family"], "family mismatch")
        items[key] = dict(family=row["family"], ast_path=row["ast_path"], source=row["source"],
                          line_sha256=view["line_sha256"], view_status=view["status"],
                          fragment=local["fragments"].get(key), fact=facts.get(key, added.get(key)),
                          original_refusal=refused.get(key), refusal=None if key in added else
                          pending.get(key, refused.get(key)))
    for token, arm in cases["arms"].items():
        items[arm["case_id"]].setdefault("arms", []).append(token)
    return dict(schema=SCHEMA, configuration=config, ast=ast, population=population,
                top=report["configuration"]["top"], denominator=fields["denominator"],
                graph=cases["graph"], files=report["configuration"]["opened_files_sha256"],
                items=items, arms=cases["arms"], links=cases["links"], case_refusals=cases["refusals"])


def load_delivery(path, expected):
    data, actual = _load(path, 64 * 1024 * 1024)
    check(actual == expected and data.get("schema") == SCHEMA, "RQ snapshot digest or schema")
    def valid(value):
        return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value)
    check(all(valid(data.get(k)) for k in ("configuration", "ast", "population", "graph", "denominator")),
          "invalid provenance")
    items = data.get("items")
    check(isinstance(items, dict) and 0 < len(items) <= 100000
          and digest(sorted(items)) == data["denominator"], "invalid denominator")
    for key, row in items.items():
        check(key == digest([data["configuration"], row["ast_path"], row["family"]])
              and row["view_status"] in ("partial", "match", "unchecked", "mismatch")
              and ((isinstance(row["fact"], dict) and row["refusal"] is None)
                   or (row["fact"] is None and isinstance(row["refusal"], str)))
              and valid(row["line_sha256"]) and valid(data["files"].get(row["source"]["file"])),
              "invalid occurrence")
    for token, arm in data["arms"].items():
        case = items.get(arm["case_id"])
        check(case and case["family"] == "case" and token in case.get("arms", [])
              and token == digest([arm["case_id"], arm["arm"]])
              and arm["ast_path"] == case["ast_path"] + f'/items/{arm["arm"]}/expressions'
              and 0 < len(arm["labels"]) <= 1024, "foreign arm")
    for link in data["links"].values():
        check(link["arm"] in data["arms"] and valid(link["assignment"]), "foreign link")
    return actual, data


def page(snapshot, values, offset, limit, render=None, **extra):
    sha, data = snapshot
    check(type(limit) is int and 1 <= limit <= 32 and type(offset) is int
          and 0 <= offset < len(values), "invalid or empty RQ page")
    result = {k: data[k] for k in ("top", "configuration", "ast", "population", "graph", "denominator")}
    result.update(snapshot_sha256=sha, limitations=LIMITS, total=len(values), offset=offset,
                  items=[render(v) if render else v for v in values[offset:offset+limit]], **extra)
    check(len(_compact_bytes(result)) <= MAX_RESPONSE_BYTES, "RQ response too large, reduce limit")
    return deepcopy(result)


def sites(snapshot, family=None, file=None, line=None, site_id=None, offset=0, limit=8):
    data = snapshot[1]
    check(line is None or (type(line) is int and line > 0), "invalid line")
    ids = [k for k, row in data["items"].items()
           if (family is None or row["family"] == family) and (site_id is None or k == site_id)
           and (file is None or row["source"]["file"] == file)
           and (line is None or row["source"]["line"] == line)]
    def render(key):
        row = data["items"][key]
        return dict(row, id=key, file_sha256=data["files"][row["source"]["file"]])
    return page(snapshot, ids, offset, limit, render=render)


def labels(snapshot, arm_id=None, guard=None, offset=0, limit=16):
    data = snapshot[1]
    check((arm_id is None) != (guard is None), "select one arm or guard")
    if guard is not None:
        check(guard in data["links"], "unknown or refused guard")
        arm_id = data["links"][guard]["arm"]
    check(arm_id in data["arms"], "unknown arm")
    arm = data["arms"][arm_id]
    return page(snapshot, arm["labels"], offset, limit, arm_id=arm_id, case_id=arm["case_id"],
                source=arm["source"], ast_path=arm["ast_path"], first_line=arm["line"],
                file_sha256=data["files"][arm["source"]["file"]],
                guards=[p for p, link in data["links"].items() if link["arm"] == arm_id])
