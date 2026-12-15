"""Property-scoped evidence for completeness reports. No inference of execution."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import re

from .completeness_delta import snapshot
from .completeness_reference import digest


def check(condition, message):
    if not condition:
        raise ValueError(message)


def attach(report, key, *, configuration_id, family, path, property_name, premises,
           trace, tool, bench_sha256, comparisons):
    """Attach checked comparisons from a trusted adapter, never a caller's pass flag."""
    items = snapshot(report)
    check(configuration_id == report["configuration_id"] and key in items, "observation profile mismatch")
    row = items[key]
    check(row["family"] == family and row["ast_path"] == path and row["outside_reason"] is None
          and row["semantic_fidelity"] == {"status": "not_assessed", "evidence": []},
          "unavailable or already qualified occurrence")
    check(report.get("status") == "passed" and property_name and premises and all(premises)
          and trace and tool and re.fullmatch("[0-9a-f]{64}", bench_sha256 or ""),
          "missing observation premise")
    seen, errors = set(), []
    for sample, expected, actual in comparisons:
        check(type(sample) is int and sample >= 0 and sample not in seen
              and all(type(bit) is int and bit in (0, 1) for bit in (expected, actual)),
              "invalid binary observation")
        seen.add(sample)
        if expected != actual:
            errors.append({"sample": sample, "expected": expected, "observed": actual})
    check(seen, "no applicable observations")
    status = "observed_counterexample" if errors else "observed_consistent"
    evidence = {"kind": "simulation_port_comparison", "property": property_name,
                "configuration_id": configuration_id, "occurrence_id": key,
                "ast_sha256": report["ast_sha256"], "reference_population_sha256": report["reference_population_sha256"],
                "trace_sha256": sha256(trace).hexdigest(), "bench_sha256": bench_sha256, "tool": tool,
                "premises": premises, "samples": len(seen), "comparison_sha256": digest(comparisons),
                "discrepancies": len(errors), "first_discrepancy": errors[0] if errors else None}
    result = deepcopy(report)
    target = next(item for item in result["items"] if item["id"] == key)
    target["semantic_fidelity"] = {"status": status, "evidence": [evidence]}
    counts = Counter(item["semantic_fidelity"]["status"] for item in result["items"]
                     if item["family"] == family and not item["outside_reason"])
    result["families"][family]["semantic_fidelity"] = dict(counts)
    return result
