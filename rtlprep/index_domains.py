"""One packed selection, conditional on execution. No inference of reachability."""
from .array_dependencies import Unsupported, layout
from .capture_omissions import at
from .completeness_delta import snapshot
from .constant_indices import integer_value
from .dynamic_conversion_candidates import require
from .instance_identity import instance_catalog
from .slice_writers import inventory
from .symbols import SignalResolver
from .typed_layout import raw_layouts


def domain(values, bounds):
    low, high = sorted(bounds)
    possible = [v for v in values if low <= v <= high]
    return dict(possible=possible, certain=possible if len(values) == 1 else [],
                out_of_bounds=[v for v in values if not low <= v <= high])


def selector_values(sel, path, local, resolve, types):
    if sel["kind"] == "IntegerLiteral":
        value = integer_value(sel["value"])
        require(value is not None and sel["type"] == "int", "unsupported_index_literal")
        return [value], {"kind": "literal"}
    require(sel["kind"] == "NamedValue", "indirect_index")
    if sel["type"] == "integer":
        candidates = [(pid, p) for parent, pid, p in local if path.startswith(parent + "/")
                      and sel.get("symbol") == f"{p['addr']} {p['name']}"]
        require(len(candidates) == 1, "unbound_iteration")
        pid, param = candidates[0]
        value = integer_value(param.get("value"))
        require(param["type"] == "integer" and param.get("isLocal") is True
                and param.get("isBody") is True and param.get("isPort") is False
                and value is not None and value == integer_value(sel.get("constant")), "iteration_mismatch")
        return [value], dict(kind="elaborated", parameter_id=pid)
    signal = resolve(sel)
    typ = layout(sel["type"])
    require(signal and types.get(signal) == sel["type"] and typ and not typ[2]
            and len(typ[1]) <= 1 and "constant" not in sel, "unqualified_index_signal")
    left, right = typ[1][0] if typ[1] else (0, 0)
    width = abs(left-right)+1
    require(width <= 8, "selector_budget")
    return range(1 << width), dict(kind="binary_domain", signal=signal, width=width)


def analyze(ast, report, index):
    rows = snapshot(report)
    pop = inventory(ast, report, index)
    resolver, types = SignalResolver(ast, index), raw_layouts(index)
    catalog = instance_catalog(ast)
    active = {r["ast_path"] for r in rows.values()
              if r["family"] == "generate_iteration" and not r["outside_reason"]}
    local = []
    for key, row in rows.items():
        parent = row["ast_path"].rpartition("/members/")[0]
        if row["family"] == "parameter" and not row["outside_reason"] and parent in active:
            local.append((parent, key, at(ast, row["ast_path"])))
    for site in pop["items"]:
        row = rows[site["id"]]
        path = row["ast_path"]
        expr = at(ast, path)["left"]
        if expr["kind"] != "ElementSelect" or not site["target"] or not site["process"]:
            continue
        owner = catalog[id(at(ast, row["instance_ast_path"]))][0]
        try:
            base = expr["value"]
            typ = layout(base["type"])
            require(base["kind"] == "NamedValue" and typ and not typ[2] and len(typ[1]) in (1, 2)
                    and layout(expr["type"]) == (typ[0], typ[1][1:], ()), "element_shape")
            values, proof = selector_values(expr["selector"], path, local,
                                            lambda x: resolver.resolve_exact(owner, x), types)
            inner = []
            if len(typ[1]) == 2:
                left, right = typ[1][1]
                step = 1 if left >= right else -1
                inner = list(range(right, left+step, step))
            site["index_domain"] = dict(**proof, **domain(values, typ[1][0]), inner_lsb_first=inner)
        except Unsupported as exc:
            site["domain_refusal"] = str(exc)
    return dict(pop, configuration_id=report["configuration_id"])
