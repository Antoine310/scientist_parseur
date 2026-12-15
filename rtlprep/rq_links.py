"""Recover facts from exact declarations beside the frozen #356 supplement."""
from collections import defaultdict

from .array_dependencies import Unsupported
from .capture_omissions import at
from .completeness_reference import digest
from .non_selection_package_candidates import package_bounds, package_value
from .rq_population import partition


def addresses(ast):
    result = defaultdict(list)

    def visit(node, path):
        if isinstance(node, list):
            for i, child in enumerate(node):
                visit(child, f"{path}/{i}")
        elif isinstance(node, dict):
            if "addr" in node:
                result[str(node["addr"])].append(path)
            for key, child in node.items():
                visit(child, f"{path}/{key}")

    visit(ast, "")
    return result


def package_link(ast, node, declarations, packages):
    address = node["symbol"].split()[0]
    paths = declarations.get(address, [])
    if len(paths) != 1 or address not in packages or at(ast, paths[0]) is not packages[address][1]:
        raise Unsupported("non_unique_package_identity")
    value = package_value(node, packages, set())
    return dict(kind="package", declaration=paths[0], **value)


def supplement(ast, report, before, stage, root=None):
    reference = partition(report)
    for field in ("configuration", "population", "ast", "denominator"):
        if before[field] != reference[field]:
            raise ValueError("different elaboration")
    residual = before["delta"]["residual"]
    if not residual.keys() <= reference["items"].keys() or any(
        not paths or not set(paths) <= set(before["affected"][key]) for key, paths in residual.items()
    ):
        raise ValueError("foreign residual")
    if digest(residual) != before["delta"]["residual_sha256"]:
        raise ValueError("changed residual")
    declarations, packages = addresses(ast), package_bounds(ast)
    links, refusals = {}, {}
    for path in sorted({p for values in residual.values() for p in values}):
        reason = before["facts"][path]["reason"]
        node = at(ast, path)
        try:
            if stage >= 358 and reason == "Conversion":
                from .rq_packed import explicit_cast
                links[path] = explicit_cast(node, root, report["configuration"])
            elif stage >= 358 and reason == "reference" and path.endswith("/value") and node["symbol"].split()[0] not in packages:
                from .rq_packed import packed_row
                links[path] = packed_row(ast, path, declarations)
            elif reason == "reference":
                links[path] = package_link(ast, node, declarations, packages)
            else:
                refusals[path] = reason
        except Unsupported as exc:
            refusals[path] = str(exc)
    remaining = {k: [p for p in paths if p in refusals] for k, paths in residual.items()}
    remaining = {k: paths for k, paths in remaining.items() if paths}
    return dict(stage=stage, before_sha256=digest(before), links=links, refusals=refusals,
                residual=remaining, residual_sha256=digest(remaining), recovered=sorted(residual.keys()-remaining.keys()))
