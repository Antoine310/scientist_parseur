"""Binary-only qualified packed rows and explicit unsigned-to-int casts."""
import re
from pathlib import Path

from .array_dependencies import layout
from .bit_widths import integral_shape, width
from .capture_omissions import at
from .census_query import file_sha
from .dynamic_conversion_candidates import require
from .non_selection_literal_candidates import decode
from .rq_enrichment import parameter


def explicit_cast(node, root, config):
    """A folded type pair alone cannot distinguish explicit from implicit casts."""
    operand = node["operand"]
    shape = integral_shape(operand.get("type"))
    require(node["kind"] == "Conversion" and node["type"] == "int" and shape is not None
            and not shape[2] and width(shape) < 32 and operand["kind"] == "NamedValue",
            "cast_shape")
    require(node["source_line_start"] == node["source_line_end"]
            and node["source_file_start"] == node["source_file_end"], "span")
    file = Path(node["source_file_start"]).resolve()
    require(root is not None and file.is_relative_to(root), "outside_checkout")
    name = file.relative_to(root).as_posix()
    require(name in config["declared_sources"] and file_sha(file) == config["opened_files_sha256"].get(name),
            "unbound_file")
    line = node["source_line_start"]
    start, stop = node["source_column_start"], node["source_column_end"]
    text = file.read_bytes().splitlines()[line-1][start-1:stop-1].decode("ascii")
    symbol = operand["symbol"].split()[-1]
    require(re.fullmatch(r"[a-zA-Z_]\w*", symbol) and text == f"int'({symbol})", "explicit_cast")
    return dict(kind="explicit_int", domain="binary", file=name, line=line, text=text,
                lsb_first=list(range(width(shape))) + [None]*(32-width(shape)))


def packed_row(ast, path, declarations):
    require(path.endswith("/value"), "not_selected")
    parent = path[:-6]
    select, node = at(ast, parent), at(ast, path)
    require(select["kind"] == "ElementSelect" and node["kind"] == "NamedValue", "selection")
    addr, name = node["symbol"].split(maxsplit=1)
    pointers = declarations.get(addr, [])
    require(len(pointers) == 1, "identity")
    pointer, = pointers
    decl = at(ast, pointer)
    scope = pointer.rsplit("/", 1)[0]
    require(scope.endswith("/body/members") and path.startswith(scope+"/")
            and decl["kind"] == "Parameter" and decl["name"] == name and decl.get("isLocal") is True
            and decl.get("isPort") is False and decl["type"] == node["type"], "local_identity")
    shape = layout(node["type"])
    require(shape and len(shape[1]) == 2 and not shape[2], "packed_layout")
    domain, ((a, b), (hi, lo)), _ = shape
    size = abs(hi-lo)+1
    total = size*(abs(a-b)+1)
    require(total <= 64 and select["type"] == f"{domain}[{hi}:{lo}]", "row_type")
    selector = select["selector"]
    require(selector["kind"] == "NamedValue" and len(declarations.get(selector["symbol"].split()[0], [])) == 1,
            "selector_identity")
    binding = parameter(ast, scope[:-len("/body/members")], parent+"/selector")
    require("value" in binding, "selector")
    index = binding["value"]
    require(min(a, b) <= index <= max(a, b), "outside")
    bits = decode(decl["value"], total, domain)
    require(set(bits) <= {"0", "1"} and decode(decl["initializer"].get("constant"), total, domain) == bits,
            "initializer")
    offset = abs(index-b)*size
    row = bits[offset:offset+size]
    for obj, expected in ((node, bits), (select, row)):
        if "constant" in obj:
            require(decode(obj["constant"], len(expected), domain) == expected, "folded_disagreement")
    return dict(kind="packed_row", declaration=pointer, selector=binding, offset=offset,
                values_lsb_first=row, evidence="elaborated_binary_value")
