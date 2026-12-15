"""Recount representation × scoped fidelity for each independent population."""
from collections import Counter, defaultdict
import re

from .census_query import _load
from .completeness import STATUSES
from .completeness_delta import MAX_REPORT_BYTES, snapshot
from .completeness_observations import check


def fidelity(report, row):
    record = row["semantic_fidelity"]
    status, evidence = record["status"], record["evidence"]
    if row["outside_reason"] is not None or status == "not_assessed":
        expected = "outside_scope" if row["outside_reason"] is not None else "not_assessed"
        check(status == expected and not evidence, "inconsistent unassessed occurrence")
        return status
    check(status in ("observed_consistent", "observed_counterexample") and len(evidence) == 1,
          "unknown qualification")
    e = evidence[0]
    check(e.get("occurrence_id") == row["id"] and e.get("kind") == "simulation_port_comparison"
          and all(e.get(k) == report[k] for k in ("configuration_id", "reference_population_sha256", "ast_sha256"))
          and all(re.fullmatch("[0-9a-f]{64}", e.get(k, "")) for k in
                  ("trace_sha256", "comparison_sha256", "bench_sha256", "ast_sha256"))
          and e.get("property") and e.get("tool") and e.get("premises"), "unbound evidence")
    n, errors = e.get("samples"), e.get("discrepancies")
    check(type(n) is int and type(errors) is int and n > 0 and 0 <= errors <= n
          and (status == "observed_consistent") == (errors == 0) == (e.get("first_discrepancy") is None),
          "inconsistent comparison")
    return status


def summarize(report):
    items = snapshot(report)
    check(report.get("status") in ("passed", "partial"), "unavailable measurement")
    tables = defaultdict(lambda: defaultdict(Counter))
    for row in items.values():
        tables[row["family"]][row["representation"]][fidelity(report, row)] += 1
    check(set(tables) == set(report["families"]), "family population mismatch")
    result = {}
    for family, table in sorted(tables.items()):
        presence = {name: sum(table.get(name, {}).values()) for name in STATUSES}
        counts = sum(table.values(), Counter())
        total = sum(presence.values())
        eligible = total - presence["outside_scope"]
        counts.pop("outside_scope", None)
        counts.setdefault("not_assessed", 0)
        expected = report["families"][family]
        check(expected["observed"] == total and expected["in_scope"] == eligible
              and expected["representation"] == presence and Counter(expected["semantic_fidelity"]) == counts,
              "family disposition mismatch")
        result[family] = {"observed": total, "in_scope": eligible, "representation": presence,
                          "joint_counts": dict(table)}
    return {"top": report["configuration"]["top"], "status": report["status"],
            "reference_population_sha256": report["reference_population_sha256"],
            "population": len(items), "view_errors": report.get("view_errors", {}), "families": result}


def matrix(paths):
    profiles = {}
    for path in paths:
        report, sha = _load(path, MAX_REPORT_BYTES)
        profile = report["configuration_id"]
        check(profile not in profiles, "duplicate configuration, use completeness-diff")
        profiles[profile] = {**summarize(report), "report_sha256": sha}
    check(profiles, "no configurations")
    return {"scope": "reported_dispositions_only", "schema_version": 1, "profiles": profiles}
