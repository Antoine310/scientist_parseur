"""Recover specific missing expression fields beside the immutable RQ1 comparison."""
from .capture_omissions import at
from .completeness_delta import snapshot
from .completeness_reference import digest
from .instance_identity import instance_catalog
from .rq_expressions import SHAPES, compare_tree
from .rq_population import reconcile
from .symbols import SignalResolver


def obstacles(node, view, resolve, path, depth=0):
    """Explain a partial comparison after rejecting structural mismatches."""
    kind = node["kind"]
    if depth > 64 or view.get("kind") == "unsupported":
        yield path, "unsupported"
    elif kind == "NamedValue":
        if not resolve(node):
            yield path, "reference"
    elif kind in SHAPES:
        if kind in ("Conversion", "RangeSelect"):
            yield path, kind
        for field in SHAPES[kind][1]:
            child, projected = node[field], view[field]
            prefix = f"{path}/{field}"
            if not isinstance(child, list):
                yield from obstacles(child, projected, resolve, prefix, depth+1)
                continue
            for i, (src, dst) in enumerate(zip(child, projected, strict=True)):
                pointer = f"{prefix}/{i}"
                if field == "conditions":
                    if set(src) != {"expr"}:
                        yield pointer, "pattern"
                        continue
                    src = src["expr"]
                    pointer += "/expr"
                yield from obstacles(src, dst, resolve, pointer, depth+1)
    elif not kind.endswith("Literal"):
        yield path, "unsupported"


def enrich(ast, report, index, graph, before, stage):
    reconcile(report, before)
    rows = snapshot(report)
    resolver, owners = SignalResolver(ast, index), instance_catalog(ast)
    facts, affected = {}, {}
    for key, item in before["items"].items():
        if item["status"] != "partial":
            continue
        row = rows[key]
        path = row["ast_path"]
        if "pointer" not in item:
            if row["family"] not in ("conditional", "process"):
                raise ValueError("unbound expression")
            causes = [(path, "control")]
        else:
            owner = owners[id(at(ast, row["instance_ast_path"]))][0]

            def resolve(node, instance=owner):
                return resolver.resolve_exact(instance, node)

            node, view = at(ast, path), at(graph, item["pointer"])
            if compare_tree(node, view, resolve, lambda *_: None) != "partial":
                raise ValueError("stale comparison")
            causes = list(obstacles(node, view, resolve, path))
        if not causes:
            raise ValueError("unexplained partial")
        affected[key] = sorted(p for p, _ in causes)
        for pointer, reason in causes:
            if facts.setdefault(pointer, {"reason": reason})["reason"] != reason:
                raise ValueError("conflicting cause")
    if stage >= 350:
        for path, fact in facts.items():
            if fact["reason"] == "Conversion":
                fact["types"] = conversion(at(ast, path))
                if stage >= 351:
                    fact["origins"] = binary_origins(fact["types"])
    return dict(stage=stage, baseline=digest(before["items"]), facts=facts, affected=affected,
                **{k: before[k] for k in ("configuration", "population", "ast", "denominator")})


def type_record(raw):
    """Retain compact Slang spelling even when the layout is outside our subset."""
    from .bit_widths import integral_shape, width

    if not isinstance(raw, str) or not raw or len(raw) > 128:
        return {"refusal": "missing_or_large_type", "sha256": digest(raw)}
    shape = integral_shape(raw)
    if shape is None:
        return {"raw": raw, "refusal": "layout"}
    hi, lo, signed, four = shape
    return dict(raw=raw, bounds=[hi, lo], width=width(shape), signed=signed, four_state=four)


def conversion(node):
    return {"source": type_record(node["operand"].get("type")),
            "destination": type_record(node.get("type"))}


def binary_origins(types):
    """Relative positions for known binary inputs only. None denotes zero fill."""
    from .bit_widths import conversion_mode, integral_shape, width

    shapes = []
    for side in ("source", "destination"):
        record = types[side]
        if "refusal" in record or record != type_record(record.get("raw")):
            return {"refusal": "unqualified_type"}
        shape = integral_shape(record["raw"])
        if width(shape) > 256:
            return {"refusal": "budget"}
        # Over {0,1} a change of state domain preserves the input bits.
        shapes.append((*shape[:3], False))
    source, dest = shapes
    try:
        mode = conversion_mode(source, dest)
    except ValueError:
        return {"refusal": "ambiguous_extension"}
    fill = width(source)-1 if mode == "sign_extend" else None
    return dict(domain="binary", mode=mode, lsb_first=[
        i if i < width(source) else fill for i in range(width(dest))])
