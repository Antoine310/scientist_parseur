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
    scopes = {}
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
            scopes[pointer] = row["instance_ast_path"]
            if facts.setdefault(pointer, {"reason": reason})["reason"] != reason:
                raise ValueError("conflicting cause")
    if stage >= 350:
        for path, fact in facts.items():
            if fact["reason"] == "Conversion":
                fact["types"] = conversion(at(ast, path))
                if stage >= 351:
                    fact["origins"] = binary_origins(fact["types"])
    if stage >= 352:
        from .constant_indices import scope_constants
        for path, fact in facts.items():
            if fact["reason"] == "RangeSelect":
                members = at(ast, scopes[path])["body"]["members"]
                constants = scope_constants(members, instance_parameters=True)
                fact["selection"] = selection(at(ast, path), constants)
    if stage >= 353:
        for path, fact in facts.items():
            if fact["reason"] == "reference":
                fact["parameter"] = parameter(ast, scopes[path], path)
    extra = {}
    if stage >= 354 and "discovery" in before:
        from .rq_premises import contexts
        extra["contexts"] = contexts(ast, rows, index, resolver, owners, before["discovery"]["contexts"])
    return dict(stage=stage, baseline=digest(before["items"]), facts=facts, affected=affected, **extra,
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


def selection(node, constants):
    """Fixed packed indices in result LSB order, not relative signal positions."""
    from .array_dependencies import layout
    from .constant_indices import evaluate, integer_value

    mode = node.get("selectionKind")
    result = {"mode": mode}
    shape = layout(node["value"].get("type"))
    output = layout(node.get("type"))
    if not shape or len(shape[1]) != 1 or shape[2]:
        return dict(result, refusal="base_layout")
    (a, b), = shape[1]
    result.update(bounds=[a, b], ascending=a < b)
    left, right = node["left"], node["right"]
    x, y = evaluate(left, constants), evaluate(right, constants)
    if x is None or y is None or any(
        "constant" in expr and integer_value(expr["constant"]) != v
        for expr, v in ((left, x), (right, y))
    ):
        return dict(result, refusal="selector")
    if mode == "Simple":
        if (x != y and (x < y) != (a < b)):
            return dict(result, refusal="direction")
        lo, hi = sorted((x, y))
    elif mode in ("IndexedUp", "IndexedDown") and y:
        lo = x if mode == "IndexedUp" else x-y+1
        hi = lo+y-1
    else:
        return dict(result, refusal="mode_or_width")
    if not min(a, b) <= lo <= hi <= max(a, b):
        return dict(result, refusal="bounds")
    if not output or output[2] or len(output[1]) != 1:
        return dict(result, refusal="result_layout")
    u, v = output[1][0]
    if abs(u-v) != hi-lo:
        return dict(result, refusal="result_width")
    indices = list(range(lo, hi+1))
    return dict(result, indices_lsb_first=indices[::-1] if a < b else indices)


def parameter(ast, instance, path):
    """Only direct or lexically enclosing parameters, never sibling generate scopes."""
    from .constant_indices import integer_value, scope_constants

    if not path.startswith(instance + "/body/members/"):
        return {"refusal": "scope"}
    node = at(ast, path)
    parts = node["symbol"].split(maxsplit=1)
    if len(parts) != 2:
        return {"refusal": "identity"}
    address, name = parts
    candidates = []
    prefix = instance
    for field in path[len(instance)+1:].split("/"):
        prefix += "/" + field
        if field == "members":
            for j, member in enumerate(at(ast, prefix)):
                if str(member.get("addr")) == address:
                    candidates.append((f"{prefix}/{j}", member))
    if len(candidates) != 1:
        return {"refusal": "identity"}
    pointer, decl = candidates[0]
    entry = scope_constants([decl], instance_parameters=True).get(address)
    if not entry or entry[0] != name or decl.get("type") != node.get("type"):
        return {"refusal": "declaration_or_layout"}
    if "constant" in node and integer_value(node["constant"]) != entry[1]:
        return {"refusal": "inconsistent_value"}
    return dict(declaration=pointer, name=name, value=entry[1], type=decl["type"],
                local=decl["isLocal"])


def changes(before, diagnosis, result):
    """Count only fields covered in the supplement, never rewrite comparison status."""
    from collections import Counter

    for key in ("configuration", "population", "ast", "denominator", "baseline", "affected"):
        if diagnosis[key] != result[key]:
            raise ValueError("changed diagnosis")
    if diagnosis["facts"] != {p: {"reason": f["reason"]} for p, f in result["facts"].items()}:
        raise ValueError("changed obstacles")
    if digest(before["items"]) != result["baseline"]:
        raise ValueError("changed baseline")
    required = {"Conversion": "origins", "RangeSelect": "selection", "reference": "parameter"}
    evidence = {"origins": "lsb_first", "selection": "indices_lsb_first", "parameter": "declaration"}
    residual, counts, families = {}, Counter(), {}
    for key, item in before["items"].items():
        state = item["status"]
        if state == "partial":
            missing = []
            for p in result["affected"][key]:
                fact = result["facts"][p]
                field = required.get(fact["reason"])
                if not field or evidence[field] not in fact.get(field, {}) or "refusal" in fact[field]:
                    missing.append(p)
            if missing:
                residual[key] = missing
            else:
                state = "supplemented"
        counts[state] += 1
        families.setdefault(item["family"], Counter())[state] += 1
    return dict(counts=counts, families=families, residual=residual, residual_sha256=digest(residual))
