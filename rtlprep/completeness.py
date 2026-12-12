"""Measure reference occurrence coverage without changing historical analysis views."""
from collections import Counter
import json
from pathlib import Path
import subprocess

from .analysis_budgets import read_ast
from .capture_omissions import at
from .census_query import file_sha
from .completeness_reference import digest, inventory
from .dependencies import build_dependency_graph
from .index import build_index
from .runner import common_slang_args, run_command

FAMILY_VIEW = {
    "instance": "index", "port": "index", "variable": "index", "net": "index",
    "assignment": "graph", "connection": "graph",
}
STATUSES = ("represented", "partial", "unsupported", "outside_scope", "omitted", "unassessed")
VIEW_FILES = {"index": "rtl_index.json", "graph": "rtl_dependencies.json",
              "local_index": "rtl_local_index.json", "structure": "rtl_structure.json"}


def reconcile(reference, objects, views, traces):
    emitted = {}
    unmatched = 0
    for view, trace in traces.items():
        for identity, (status, reason, paths) in trace.items():
            for pointer in paths:
                at(views[view], pointer)
            key = objects.get(identity)
            if key is None:
                unmatched += 1
                continue
            if key in emitted:
                raise ValueError("multiple engine dispositions for one completeness occurrence")
            emitted[key] = (status, reason, [{"view": view, "pointer": p} for p in paths])
    report, totals = [], {}
    for entry in reference:
        view = FAMILY_VIEW.get(entry["family"])
        key = entry["id"]
        if entry["outside_reason"] is not None:
            status, reason, pointers = "outside_scope", entry["outside_reason"], []
        elif key in emitted:
            status, reason, pointers = emitted[key]
        elif not view:
            status, reason, pointers = "unassessed", "no_occurrence_adapter", []
        elif view not in views:
            status, reason, pointers = "unassessed", "projection_unavailable", []
        else:
            status, reason, pointers = "omitted", "no_producer_disposition", []
        if status not in STATUSES:
            raise ValueError("unrecognized projection status")
        count = totals.setdefault(entry["family"], Counter({name: 0 for name in STATUSES}))
        count[status] += 1
        fidelity = "outside_scope" if status == "outside_scope" else "not_assessed"
        report.append({**entry, "representation": status, "reason": reason, "locators": pointers,
                       "semantic_fidelity": {"status": fidelity, "evidence": []}})
    summary = {family: {"observed": sum(counter.values()),
                        "in_scope": sum(counter.values()) - counter["outside_scope"],
                        "representation": dict(counter),
                        "semantic_fidelity": {"not_assessed": sum(counter.values()) - counter["outside_scope"]}}
               for family, counter in sorted(totals.items())}
    return report, summary, unmatched


def project(ast, top):
    views, traces, errors = {}, {}, {}
    idx = {}
    try:
        index = build_index(ast, expected_top=top, occurrence_trace=idx)
    except ValueError as exc:
        return views, traces, {"index": str(exc), "graph": "index_unavailable"}
    views["index"], traces["index"] = index, idx
    expr, connections = {}, {}
    try:
        graph = build_dependency_graph(ast, expected_top=top, index=index,
                                       expression_trace=expr, connection_trace=connections)
    except ValueError as exc:
        errors["graph"] = str(exc)
    else:
        if expr.keys() & connections.keys():
            raise ValueError("an assignment identity collides with a connection")
        views["graph"], traces["graph"] = graph, {**expr, **connections}
    return views, traces, errors


def measure(ast, top, configuration_id, normalize, *, structural_details=False):
    reference, objects, unmapped, opaque = inventory(ast, top, configuration_id, normalize)
    views, traces, errors = project(ast, top)
    rows, families, unmatched = reconcile(reference, objects, views, traces)
    if structural_details:
        from .completeness_structure import supplement
        supplement(ast, objects, rows, families, views, errors)
    result = {
        "scope": "serialized_slang_elaboration_v1", "schema_version": 1,
        "reference_population_sha256": digest(reference),
        "reference_status": "partial_opaque_instance_bodies" if opaque else "completed_for_serialized_ast",
        "opaque_scopes": opaque, "unmapped_ast_kinds": unmapped,
        "view_errors": errors, "unmatched_view_occurrences": unmatched, "families": families, "items": rows,
    }
    return result, views


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run(design, root, out, timeout, *, structural_details=False):
    root, out = root.resolve(), out.resolve()

    def normalize(name):
        return Path(name).resolve().relative_to(root).as_posix()

    declared_sources = [normalize(path) for path in design.sources]
    declared = {name: file_sha(root / name) for name in declared_sources}
    include_dirs = [normalize(path) for path in design.includes]
    out.mkdir(parents=True)
    ast_path, deps = out / "elaborated_ast.json", out / "frontend-dependencies.txt"
    cmd = ["slang", "--disable-instance-caching", "--ast-json", str(ast_path),
           "--ast-json-source-info", "--all-deps", str(deps), *common_slang_args(design)]
    frontend = run_command(cmd, "completeness-frontend", out, timeout)
    if frontend["status"] != "passed":
        write_json(out / "completeness.json", {"schema_version": 1, "status": frontend["status"],
                                               "reference_status": "unavailable_frontend_failed"})
        return frontend["status"], {}
    opened = {normalize(name) for name in deps.read_text().splitlines() if name}
    used = {name: file_sha(root / name) for name in sorted(opened)}
    if any(used.get(name) != sha for name, sha in declared.items()):
        raise ValueError("frontend dependency list or declared source identity disagrees with the manifest")
    version = subprocess.check_output(["slang", "--version"], text=True, timeout=10).strip()
    config = {"top": design.top, "frontend": version, "declared_sources": declared_sources, "defines": list(design.defines),
              "include_dirs": include_dirs, "opened_files_sha256": used, "instance_caching": False}
    config_id = digest(config)
    try:
        measured, views = measure(read_ast(ast_path), design.top, config_id, normalize,
                                  structural_details=structural_details)
    except ValueError as exc:
        write_json(out / "completeness.json", {"schema_version": 1, "status": "failed",
                   "configuration": config, "configuration_id": config_id, "ast_sha256": file_sha(ast_path),
                   "reference_status": "unavailable_reference_failed", "reason": str(exc)})
        return "failed", {}
    if {name: file_sha(root / name) for name in used} != used:
        raise ValueError("source changed during the completeness measurement")
    view_files = {}
    for name, data in views.items():
        path = out / VIEW_FILES[name]
        write_json(path, data)
        view_files[name] = {"file": path.name, "sha256": file_sha(path)}
    status = "partial" if measured["opaque_scopes"] or measured["view_errors"] or measured["unmatched_view_occurrences"] else "passed"
    report = {**measured, "status": status, "configuration": config, "configuration_id": config_id,
              "ast_sha256": file_sha(ast_path), "views": view_files}
    write_json(out / "completeness.json", report)
    return status, measured["families"]
