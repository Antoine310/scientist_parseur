"""Compare representation and fidelity for an unchanged reference population."""
from collections import Counter

from .census_query import _load
from .completeness import STATUSES
from .completeness_reference import MAX_OCCURRENCES, digest

MAX_REPORT_BYTES = 128 * 1024 * 1024
REFERENCE_FIELDS = ("id", "family", "ast_path", "instance_ast_path", "source", "ast_kind", "outside_reason")


def snapshot(report):
    if (report.get("scope") != "serialized_slang_elaboration_v1" or report.get("schema_version") != 1
            or report.get("reference_status") != "completed_for_serialized_ast"
            or report.get("opaque_scopes")):
        raise ValueError("coverage comparison requires a complete serialized reference")
    configuration = report.get("configuration")
    config_id = report.get("configuration_id")
    if not isinstance(configuration, dict) or config_id != digest(configuration):
        raise ValueError("invalid completeness configuration digest")
    rows = report.get("items")
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_OCCURRENCES:
        raise ValueError("invalid completeness population")
    normalized, identities, paths = [], {}, set()
    for row in rows:
        key, path, family = row["id"], row["ast_path"], row["family"]
        if (key in identities or path in paths or not isinstance(path, str) or not path.startswith("/design/")
                or key != digest([config_id, path, family])):
            raise ValueError("invalid or duplicate completeness identity")
        disposition = row.get("representation")
        outside = row.get("outside_reason")
        fidelity = row.get("semantic_fidelity")
        if (disposition not in STATUSES or (outside is not None) != (disposition == "outside_scope")
                or not isinstance(fidelity, dict) or not isinstance(fidelity.get("status"), str)
                or not isinstance(fidelity.get("evidence"), list)):
            raise ValueError("invalid completeness disposition")
        paths.add(path)
        normalized.append({name: row[name] for name in REFERENCE_FIELDS})
        identities[key] = row
    if report.get("reference_population_sha256") != digest(normalized):
        raise ValueError("invalid completeness reference population digest")
    return identities


def compare(before, after):
    left, right = snapshot(before), snapshot(after)
    if before["configuration_id"] != after["configuration_id"]:
        raise ValueError("coverage comparison requires the same elaborated configuration")
    if before["reference_population_sha256"] != after["reference_population_sha256"] or left.keys() != right.keys():
        raise ValueError("coverage comparison requires the same reference population")
    families, changes = {}, []
    for key, old in left.items():
        new = right[key]
        family = old["family"]
        counts = families.setdefault(family, {"observed": 0, "representation_transitions": Counter(),
                                             "semantic_fidelity_transitions": Counter(), "receipts_changed": 0})
        representation = (old["representation"], new["representation"])
        semantics = (old["semantic_fidelity"]["status"], new["semantic_fidelity"]["status"])
        counts["observed"] += 1
        counts["representation_transitions"][" -> ".join(representation)] += 1
        counts["semantic_fidelity_transitions"][" -> ".join(semantics)] += 1
        previous = {k: old[k] for k in ("representation", "reason", "semantic_fidelity")}
        current = {k: new[k] for k in previous}
        if previous != current:
            changes.append({"id": key, "family": family, "ast_path": old["ast_path"],
                            "before": previous, "after": current})
            counts["receipts_changed"] += 1
    return {"schema_version": 1, "scope": "exact_configuration_and_reference_population",
            "configuration_id": before["configuration_id"],
            "reference_population_sha256": before["reference_population_sha256"],
            "population": len(left), "families": families, "changes": changes,
            "view_errors": [before.get("view_errors", {}), after.get("view_errors", {})]}


def compare_files(before, after):
    lhs, lhs_sha = _load(before, MAX_REPORT_BYTES)
    rhs, rhs_sha = _load(after, MAX_REPORT_BYTES)
    return {**compare(lhs, rhs), "input_sha256": [lhs_sha, rhs_sha]}
