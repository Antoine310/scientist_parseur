"""Bounded structural projection from Slang's elaborated symbol table."""
from __future__ import annotations

import argparse
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import shlex

from .index import SOURCE_FINGERPRINT_SCOPE
from .instance_identity import MAX_INSTANCES, MAX_INSTANCE_MEMBERS, MAX_INSTANCE_DEPTH
from .manifest import load_design
from .runner import common_slang_args, fingerprint

SLANG_VERSION = "12.1.0"
BINDING_VERSION = "1.0.0"
MAX_HIERARCHY_BYTES = 16 * 1024 * 1024
ARTIFACT = "rtl_hierarchy.json"


def elaborate(design):
    try:
        from pyslang import driver
        from pyslang import __version__ as slang_version
    except ImportError as exc:
        raise ValueError("Install the optional RTLPrep hierarchy extra for Python 3.11+") from exc
    if slang_version != SLANG_VERSION or version("nanobind-backend") != BINDING_VERSION:
        raise ValueError("Unexpected pyslang or nanobind-backend version")

    original = fingerprint(design)
    frontend = driver.Driver()
    frontend.addStandardArgs()
    options = driver.CommandLineOptions()
    options.expandEnvVars = False
    command = ["slang", "--disable-instance-caching", *common_slang_args(design)]
    if not (frontend.parseCommandLine(shlex.join(command), options)
            and frontend.processOptions() and frontend.parseAllSources()):
        raise ValueError("Slang did not accept the manifest inputs")
    compilation = frontend.createCompilation()
    frontend.reportCompilation(compilation, True)
    if not frontend.reportDiagnostics(True):
        raise ValueError("Slang refused strict elaboration")
    tops = compilation.getRoot().topInstances
    if len(tops) != 1 or tops[0].name != design.top or not tops[0].isModule:
        raise ValueError("Expected exactly the requested module top")

    return frontend, compilation, original


def project(design, *, input_bindings=(), include_buffers=False):
    frontend, compilation, original = elaborate(design)
    from pyslang import BufferKind, ast, __version__ as slang_version
    tops = compilation.getRoot().topInstances
    instances = {}
    requested = set(input_bindings)
    if len(requested) != len(input_bindings):
        raise ValueError("Duplicate input binding target")
    bindings = {}
    visited = 0

    def location(loc):
        manager = frontend.sourceManager
        if not manager.isFileLoc(loc):
            return None
        file = manager.getFullPath(loc.buffer)
        if not file.name:
            return None
        return {"file": str(file.resolve()), "line": manager.getLineNumber(loc),
                "column": manager.getColumnNumber(loc)}

    def include_receipts():
        manager = frontend.sourceManager
        rows = []
        for buffer in manager.getAllBuffers():
            if manager.getBufferKind(buffer) != BufferKind.IncludeFile:
                continue
            parent = manager.getIncludedFrom(buffer)
            where = location(parent)
            file = manager.getFullPath(buffer)
            if where is None or not file.is_absolute():
                raise ValueError("Unresolved compiler include provenance")
            data = manager.getSourceText(buffer).removesuffix("\0").encode()
            rows.append({"path": str(file), "sha256": sha256(data).hexdigest(),
                         "included_from": where})
        return sorted(rows, key=lambda r: (r["path"], r["included_from"]["file"],
                                          r["included_from"]["line"], r["included_from"]["column"]))

    def ports(node):
        result = {}
        for port in node.body.portList:
            if not port.name or port.name in result:
                raise ValueError(f"Unproven port identity at {node.hierarchicalPath}")
            if isinstance(port, ast.PortSymbol) and not port.isNullPort:
                facts = {"kind": "data", "direction": port.direction.name,
                         "packed_width": port.type.bitWidth if port.type.isIntegral else None}
            elif isinstance(port, ast.InterfacePortSymbol) and not port.isInvalid:
                definition = port.interfaceDef
                facts = {"kind": "interface", "direction": None, "packed_width": None,
                         "interface": definition.name if definition is not None else None,
                         "modport": port.modport or None}
            else:
                raise ValueError(f"Unsupported port kind at {node.hierarchicalPath}.{port.name}")
            result[port.name] = {"name": port.name, "source": location(port.location), **facts}
        return list(result.values())

    def record_binding(node, parent, connection):
        port = connection.port
        key = (node.hierarchicalPath, port.name)
        if key not in requested:
            return
        if key in bindings:
            raise ValueError(f"Duplicate elaborated input binding at {key}")
        expr = connection.expression
        row = {"instance": key[0], "port": key[1],
               "use": location(expr.sourceRange.start) if expr is not None else None}
        if not isinstance(port, ast.PortSymbol) or port.direction != ast.ArgumentDirection.In:
            row["status"] = "not_input"
        elif not port.type.isIntegral or port.type.bitWidth != 1:
            row["status"] = "not_scalar"
        elif not isinstance(expr, ast.NamedValueExpression) or expr.hasHierarchicalReference:
            row["status"] = "not_simple_name"
        else:
            symbol = expr.symbol
            if (not isinstance(symbol, (ast.NetSymbol, ast.VariableSymbol))
                    or parent is None or symbol.hierarchicalPath != parent + "." + symbol.name
                    or not symbol.type.isIntegral or symbol.type.bitWidth != 1):
                row["status"] = "not_parent_scalar"
            else:
                row.update(status="bound", parent_symbol=symbol.hierarchicalPath,
                           declaration=location(symbol.location))
        bindings[key] = row

    def walk(members, parent=None, depth=0):
        nonlocal visited
        if depth > MAX_INSTANCE_DEPTH:
            raise ValueError("instance_identity_depth_budget")
        for node in members:
            visited += 1
            if visited > MAX_INSTANCE_MEMBERS:
                raise ValueError("instance_identity_inventory_budget")
            if isinstance(node, ast.InstanceSymbol):
                path = node.hierarchicalPath
                if (not path or path in instances or (parent is None and path != design.top)
                        or (parent is not None and not path.startswith(parent + "."))):
                    raise ValueError(f"Unproven instance identity: {path!r}")
                if len(instances) >= MAX_INSTANCES:
                    raise ValueError("instance_identity_count_budget")
                if not (node.isModule or node.isInterface):
                    raise ValueError(f"Unsupported instance kind: {path}")
                if node.body.isUninstantiated:
                    raise ValueError(f"Inactive instance in active hierarchy: {path}")
                instances[path] = {
                    "path": path, "parent": parent, "module": node.definition.name,
                    "kind": "interface" if node.isInterface else "module",
                    "source": location(node.location), "definition_source": location(node.definition.location),
                    "ports": ports(node),
                }
                if path in binding_instances:
                    for connection in node.portConnections:
                        record_binding(node, parent, connection)
                walk(node.body, path, depth + 1)
            elif isinstance(node, ast.InstanceArraySymbol) and not node.isUninstantiated:
                walk(node.elements, parent, depth + 1)
            elif isinstance(node, ast.GenerateBlockArraySymbol) and not node.isUninstantiated:
                walk(node.entries, parent, depth + 1)
            elif isinstance(node, ast.GenerateBlockSymbol) and not node.isUninstantiated:
                walk(node, parent, depth + 1)

    binding_instances = {path for path, _ in requested}
    walk(tops)
    if requested != bindings.keys():
        raise ValueError(f"Unresolved input bindings: {sorted(requested - bindings.keys())}")
    if fingerprint(design) != original:
        raise ValueError("Declared sources changed during native projection")
    return {
        "schema_version": 1, "scope": "active_elaborated_instances_and_declared_ports",
        "backend": "pyslang", "slang_version": slang_version, "binding_version": BINDING_VERSION,
        "top": design.top, "source_fingerprint": original,
        "source_fingerprint_scope": SOURCE_FINGERPRINT_SCOPE, "transitive_includes_verified": False,
        "counts": {"instances": len(instances), "ports": sum(len(i["ports"]) for i in instances.values()),
                   "members_visited": visited},
        "instances": [instances[path] for path in sorted(instances)],
        **({"include_buffers": include_receipts()} if include_buffers else {}),
        **({"input_bindings": [bindings[key] for key in sorted(bindings)]} if requested else {}),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        data = project(load_design(args.manifest))
        raw = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()
        if len(raw) > MAX_HIERARCHY_BYTES:
            raise ValueError("Native hierarchy output exceeds its byte budget")
        with args.output.open("xb") as target:
            target.write(raw)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(2, f"Native hierarchy projection refused: {exc}\n")


if __name__ == "__main__":
    main()
