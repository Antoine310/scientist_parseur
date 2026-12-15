"""Per-site evidence on the fixed #365 residual, preserving unknowns."""
import re
from .array_dependencies import Unsupported
from .bit_widths import integral_shape, width
from .capture_omissions import at
from .completeness_delta import snapshot
from .completeness_reference import digest
from .dynamic_conversion_candidates import require
from .rq_links import addresses


def word(raw, typ):
    """Known nonnegative Slang values only. Keep explicit width including leading zeros."""
    require(isinstance(raw, str) and len(raw) <= 65548, "value_budget")
    layout = integral_shape(typ)
    if raw.isascii() and raw.isdecimal():
        require(layout and len(raw) <= 20, "unsized")
        bits, value = width(layout), int(raw)
        require(value.bit_length() <= bits-int(layout[2]), "signed_range")
    else:
        m = re.fullmatch(r"([1-9][0-9]{0,4})'([bhd])([0-9a-fA-F]+)", raw)
        require(m and int(m[1]) <= 65536, "unknown_or_width")
        bits = int(m[1])
        require(not layout or bits == width(layout), "width_conflict")
        require(m[2] != "d" or len(m[3]) <= 128, "decimal_budget")
        try:
            value = int(m[3], {"b": 2, "h": 16, "d": 10}[m[2]])
        except ValueError as exc:
            raise Unsupported("invalid_digits") from exc
        require(value.bit_length() <= bits, "overflow")
    return bits, format(value, "x")


def parameter(ast, path, declared):
    node = at(ast, path)
    require(node["kind"] == "Parameter" and declared.get(str(node["addr"])) == [path], "identity")
    require((node.get("isLocal"), node.get("isPort")) in ((True, False), (False, True)), "scope")
    bits, digits = word(node["value"], node["type"])
    init = node.get("initializer")
    if init is None:
        scope = at(ast, path.rsplit("/members/", 1)[0])
        require(scope.get("branchKind") == "LoopIteration" and not scope.get("isUninstantiated")
                and node["isLocal"], "missing_initializer")
    else:
        require(word(init.get("constant"), node["type"]) == (bits, digits), "fold_disagreement")
    return dict(name=node["name"], type=node["type"], width=bits, hex=digits,
                local=node["isLocal"], initializer=init["kind"] if init else "iteration",
                evidence="elaborated_value")


def population(report, baseline, previous):
    rows = snapshot(report)
    inventory = baseline["inventory"]
    items = inventory["items"]
    if (previous["stage"] != 365 or baseline["stage"] != 362 or previous["prior_sha256"] != digest(baseline)
            or previous["configuration"] != report["configuration_id"] or previous["ast"] != report["ast_sha256"]
            or baseline["configuration"] != previous["configuration"] or digest(sorted(items)) != inventory["ids_sha256"]):
        raise ValueError("unbound baseline")
    unlinked = {k for k, v in items.items() if v["link"] == "none"}
    linked = {k for k, v in previous["sites"].items() if v["kind"] != "incomplete"}
    roots = set(previous["root_cases"])
    expected = sorted(unlinked - linked - roots)
    if (linked & roots or not (roots | previous["sites"].keys()) <= unlinked
            or digest(sorted(unlinked)) != inventory["no_link_sha256"] or expected != previous["remaining"]
            or digest(expected) != previous["remaining_sha256"]):
        raise ValueError("residual mismatch")
    sites = {}
    for key in expected:
        row = rows[key]
        if (row["representation"] != "unassessed" or row["outside_reason"]
                or (items[key]["path"], items[key]["family"]) != (row["ast_path"], row["family"])):
            raise ValueError("foreign site")
        sites[key] = {k: row[k] for k in ("family", "ast_path", "instance_ast_path", "source")}
    return sites


def analyze(ast, report, baseline, previous, stage, vector_provider=None):
    sites = population(report, baseline, previous)
    declared = addresses(ast)
    if stage >= 368:
        from .typed_layout import Types
        types = Types(ast)
    facts, refusals = {}, {}
    for key, row in sites.items():
        path = row["ast_path"]
        try:
            if row["family"] == "parameter":
                facts[key] = parameter(ast, path, declared)
            elif stage >= 367 and row["family"] == "element_select":
                from .rq_indices import element
                facts[key] = element(ast, path, declared, baseline["orders"])
            elif stage >= 367 and row["family"] in ("generate_loop", "generate_iteration", "generate_scope", "genvar"):
                from .rq_indices import generated
                facts[key] = generated(ast, path, declared)
            elif stage >= 368:
                from .rq_evaluate import folded, runtime
                node = at(ast, path)
                if (vector_provider and row["family"] in ("binary_operator", "conversion", "unary_operator")
                        and "constant" not in node):
                    vectors = vector_provider(row, node)
                    facts[key], _ = runtime(ast, path, declared, types, baseline["orders"], vectors)
                else:
                    facts[key] = folded(ast, path, row["instance_ast_path"], declared, types)
        except Unsupported as exc:
            refusals[key] = str(exc)
    remaining = sorted(sites.keys()-facts.keys())
    return dict(stage=stage, configuration=report["configuration_id"], ast=report["ast_sha256"],
                previous_sha256=digest(previous), sites=sites, facts=facts, refusals=refusals,
                remaining=remaining, remaining_sha256=digest(remaining))
