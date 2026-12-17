"""Conservative effective parameter values from a single elaborated Slang AST."""
import re
from copy import deepcopy

from .dependencies import _integral_cast_type
from .index import source_location
from .instance_identity import instance_catalog, CONTAINERS
from .native_ledger import require


def integral(raw):
    shape = _integral_cast_type(raw)
    if shape is None or shape[0] > 64:
        return None
    width, signed, four = shape
    return dict(width=width, signed=signed, four_state=four)


def bits(raw, shape):
    """Only explicit, sized, fully binary-valued Slang constants. No implicit wrap."""
    if not shape or not isinstance(raw, str) or len(raw) > 96:
        return None
    m = re.fullmatch(r"(-?)([1-9][0-9]?)'(s?)([bdoh])([0-9a-fA-F]+)", raw)
    if not m or int(m[2]) != shape["width"] or bool(m[3]) != shape["signed"]:
        return None
    width = shape["width"]
    try:
        value = int(m[5], dict(b=2, d=10, o=8, h=16)[m[4]])
    except ValueError:
        return None
    if m[1]:
        if not shape["signed"] or value > 1 << (width-1):
            return None
        value = -value
    elif value >= 1 << (width - int(shape["signed"])):
        return None
    return format(value % (1 << width), f"0{width}b")


def start(node):
    if not isinstance(node, dict):
        return None
    return source_location({k: node.get(k+"_start")
                            for k in ("source_file", "source_line", "source_column")})


def _parameter(path, node):
    init = node.get("initializer")
    shape = integral(node.get("type"))
    value = bits(node.get("value"), shape)
    row = dict(instance=path, name=node["name"], declaration=source_location(node),
               initializer=start(init), type=node.get("type"), shape=shape)
    if not all(loc and all(loc.values()) for loc in (row["declaration"], row["initializer"])):
        return dict(row, status="missing_location")
    if value is None:
        return dict(row, status="unsupported_value_or_type")
    if init.get("type") != node["type"] or bits(init.get("constant"), shape) != value:
        return dict(row, status="initializer_disagreement")
    return dict(row, status="effective_bits", bits=value)


class InstanceParameters:
    """Addresses are local lookup keys. Only paths and coordinates leave this object."""

    def __init__(self, ast: dict):
        catalog = instance_catalog(ast)
        self._rows = {}
        self._bindings = {}

        def visit(nodes):
            for node in nodes:
                if not isinstance(node, dict) or node.get("isUninstantiated") is True:
                    continue
                if node.get("kind") in CONTAINERS:
                    visit(node.get("members", []))
                elif node.get("kind") == "Instance":
                    path = catalog[id(node)][0]
                    members = node["body"]["members"]
                    for decl in members:
                        if not isinstance(decl, dict) or decl.get("kind") != "Parameter" or (
                                decl.get("isPort") is not True or decl.get("isLocal") is not False):
                            continue
                        address, name = decl.get("addr"), decl.get("name")
                        require(type(address) is int and address > 0 and isinstance(name, str)
                                and bool(name), "parameter identity")
                        require((path, name) not in self._rows and (path, address) not in self._bindings,
                                "duplicate parameter")
                        self._rows[path, name] = _parameter(path, decl)
                        self._bindings[path, address] = name
                    visit(members)

        visit(ast["design"]["members"])

    def report(self) -> dict:
        return dict(schema="instance_parameters_v1", scope="direct nonlocal value parameter ports",
                    items=[deepcopy(self._rows[k]) for k in sorted(self._rows)])

    def resolve(self, path: str, ref: dict):
        """Refuse an unrelated, untyped or inconsistent reference, even if names agree."""
        token = ref.get("symbol")
        if ref.get("kind") != "NamedValue" or not isinstance(token, str):
            return None
        match = re.fullmatch(r"([1-9][0-9]{0,23}) (.+)", token)
        if not match or self._bindings.get((path, int(match[1]))) != match[2]:
            return None
        row = self._rows[path, match[2]]
        if (row["status"] != "effective_bits" or ref.get("type") != row["type"]
                or bits(ref.get("constant"), row["shape"]) != row["bits"]):
            return None
        return deepcopy(row)
