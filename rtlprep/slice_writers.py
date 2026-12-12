"""Location-only inventory over explicit, active nonblocking assignment sites."""
from .addition_candidates import endpoint
from .array_dependencies import Unsupported, decompose, layouts
from .capture_omissions import at
from .completeness_delta import snapshot
from .dynamic_conversion_candidates import require
from .instance_identity import instance_catalog
from .symbols import SignalResolver
from .typed_layout import raw_layouts


def inventory(ast, report, index):
    rows = snapshot(report)
    require(report["status"] == "passed", "incomplete_projection")
    catalog = instance_catalog(ast)
    resolver = SignalResolver(ast, index)
    raw, declared = raw_layouts(index), layouts(index)
    processes = {r["ast_path"]: k for k, r in rows.items()
                 if r["family"] == "process" and not r["outside_reason"]}
    items = []
    for key, row in rows.items():
        if row["family"] != "assignment" or row["outside_reason"]:
            continue
        path = row["ast_path"]
        node = at(ast, path)
        if node.get("isNonBlocking") is not True:
            continue
        owner = catalog[id(at(ast, row["instance_ast_path"]))][0]
        while path and path not in processes:
            path = path.rpartition("/")[0]
        entry = dict(id=key, process=processes.get(path), target=None, source=row["source"])
        items.append(entry)
        try:
            lhs = node["left"]
            base, chain = decompose(lhs)
            target = resolver.resolve_exact(owner, base)
            require(target is not None and raw.get(target) == base.get("type"), "unresolved_base")
            entry["target"] = target
            require(path and len(chain) <= 1, "unsupported_context_or_selection")
            loc = endpoint(lhs, lambda x: resolver.resolve_exact(owner, x), raw, declared)
            require(not loc["outer_packed_indices"], "nested_coordinates")
            entry.update(status="located", bits=loc["bits_lsb_first"])
        except Unsupported as exc:
            entry.update(status="unknown", reason=str(exc))
    return dict(scope="explicit_active_nba_lhs_only", ast_sha256=report["ast_sha256"],
                reference_population_sha256=report["reference_population_sha256"], items=items)
