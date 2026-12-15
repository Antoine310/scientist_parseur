"""Finite two-state domains of ordinary case selectors, independent of path feasibility."""
from .array_dependencies import Unsupported
from .bit_widths import integral_shape, width
from .capture_omissions import at
from .completeness_delta import snapshot
from .constant_indices import evaluate, integer_value
from .dynamic_conversion_candidates import require
from .instance_identity import instance_catalog
from .rq_enrichment import selection
from .rq_links import addresses, package_bounds, package_link
from .symbols import SignalResolver


def scalar_enum(ast, instance, raw, declarations):
    """Direct local typedef of a scalar logic enum with implicit encodings."""
    prefix = instance+"/body/members"
    owner = at(ast, instance)["body"]["name"]

    def direct(token, kind):
        addr, _, name = token.partition(" ")
        paths = declarations.get(addr, [])
        require(len(paths) == 1 and paths[0].rsplit("/", 1)[0] == prefix, "enum_scope")
        decl = at(ast, paths[0])
        require(decl["kind"] == kind and name == owner+"."+decl["name"], "enum_name")
        return paths[0], decl

    alias_path, alias = direct(raw, "TypeAlias")
    path, enum = direct(alias["target"], "EnumType")
    require(enum["baseType"] == "logic" and alias["name"] == enum["name"]
            and 1 <= len(enum["members"]) <= 2, "enum_type")
    codes = {}
    names = set()
    for i, member in enumerate(enum["members"]):
        addr = str(member["addr"])
        require(member["kind"] == "EnumValue" and "initializer" not in member
                and member["name"] not in names and declarations.get(addr) == [f"{path}/members/{i}"]
                and member["value"] == f"1'b{i}", "enum_encoding")
        names.add(member["name"])
        codes[addr+" "+member["name"]] = i
    return dict(alias=alias_path, declaration=path, token=alias["target"], codes=codes)


def positions(expr, resolve, depth=0):
    """Signal and declared index for each selector bit, most significant first."""
    require(depth < 8, "selector_depth")
    kind = expr["kind"]
    if kind == "Concatenation":
        require(1 <= len(expr["operands"]) <= 8, "concat_width")
        return [pair for child in expr["operands"] for pair in positions(child, resolve, depth+1)]
    require(kind in ("RangeSelect", "ElementSelect", "NamedValue"), "selector_shape")
    base = expr if kind == "NamedValue" else expr["value"]
    signal = resolve(base)
    shape = integral_shape(base["type"])
    require(signal and shape and not shape[2], "selector_binding")
    if kind == "RangeSelect":
        result = selection(expr, {})
        require("indices_lsb_first" in result, "selector_range")
        indices = reversed(result["indices_lsb_first"])
    elif kind == "ElementSelect":
        index = evaluate(expr["selector"], {})
        require(index is not None and shape[1] <= index <= shape[0], "selector_index")
        indices = [index]
    else:
        require(width(shape) <= 8, "selector_width")
        indices = range(shape[0], shape[1]-1, -1)
    return [[signal, i] for i in indices]


def dispatch(bits, labels, default):
    require(1 <= bits <= 8 and labels and all(labels), "invalid_domain")
    table = ["default" if default else "unmatched"]*(1 << bits)
    for i, group in enumerate(labels):
        for value in group:
            require(type(value) is int and 0 <= value < len(table), "invalid_label")
            require(type(table[value]) is not int, "overlap")
            table[value] = i
    return table


def domain(ast, node, instance, resolve, declarations, packages):
    require(node["condition"] == "Normal" and node["check"] in ("None", "Unique", "Unique0", "Priority"),
            "case_mode")
    expr = node["expr"]
    shape = integral_shape(expr["type"])
    enum = None
    if shape is None:
        enum = scalar_enum(ast, instance, expr["type"], declarations)
        signal = resolve(expr)
        require(signal and expr["kind"] == "NamedValue", "enum_selector")
        bits = [[signal, 0]]
    else:
        require(not shape[2] and width(shape) <= 8, "selector_layout")
        bits = positions(expr, resolve)
        require(len(bits) == width(shape), "selector_width")
    origins = []

    def label(n):
        if enum:
            require(n["kind"] == "NamedValue" and n["type"] == enum["token"]
                    and n["symbol"] in enum["codes"], "enum_label")
            origins.append(enum["declaration"])
            value = enum["codes"][n["symbol"]]
        elif n["kind"] == "NamedValue":
            package = package_link(ast, n, declarations, packages)
            digits = package["values_lsb_first"]
            require(len(digits) == len(bits) and set(digits) <= {"0", "1"}, "package_width")
            origins.append(package["declaration"])
            value = int("".join(reversed(digits)), 2)
        else:
            require(n["kind"] == "Conversion" and n["operand"]["kind"] == "IntegerLiteral", "label_kind")
            for part in (n, n["operand"]):
                layout = integral_shape(part["type"])
                require(layout and not layout[2] and width(layout) == len(bits), "literal_width")
            origins.append(None)
            value = evaluate(n, {})
        require(value is not None and ("constant" not in n or integer_value(n["constant"]) == value),
                "label_disagreement")
        return value

    labels = [[label(n) for n in group["expressions"]] for group in node["items"]]
    return dict(bits_msb_first=bits, groups=labels, declarations=origins, enum=enum,
                dispatch=dispatch(len(bits), labels, "defaultCase" in node))


def add_domains(ast, report, index, result):
    rows = snapshot(report)
    resolver, owners = SignalResolver(ast, index), instance_catalog(ast)
    declarations, packages = addresses(ast), package_bounds(ast)
    for key, case in result["cases"].items():
        instance = rows[key]["instance_ast_path"]
        owner = owners[id(at(ast, instance))][0]
        try:
            case["domain"] = domain(ast, at(ast, case["path"]), instance,
                                    lambda n: resolver.resolve_exact(owner, n), declarations, packages)
        except Unsupported as exc:
            case["domain"] = dict(refusal=str(exc))
