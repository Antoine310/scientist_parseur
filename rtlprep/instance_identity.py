"""Call-local qualified identities for active elaborated module instances.

Named generate scopes are path components, not module instances. A port
connection belongs to the enclosing module, not a fabricated scope instance.
Unproven scope identity fails closed only when an instance is encountered.
No AST addresses are serialized. No source regex or iteration ordinal guessing.
"""
from __future__ import annotations

import re
from typing import Any

MAX_INSTANCE_MEMBERS = 200_000
MAX_INSTANCE_DEPTH = 128
MAX_INSTANCES = 8192
IDENT = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*(?:\[[0-9]+\])?\Z")
CONTAINERS = ("GenerateBlock", "GenerateBlockArray", "Scope")


LOOP_NAME = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*")
LOOP_SYMBOL = re.compile(r"[0-9]{1,24} ([A-Za-z_$][A-Za-z0-9_$]*)")
LOOP_VALUE = re.compile(r"(?:0|-?[1-9][0-9]{0,9})")


def generate_iteration_labels(array):
    """Bind Slang loop children to their implicit elaborated genvar values."""
    name, token, members = array.get("name"), array.get("loopVariable"), array.get("members")
    if (not isinstance(name, str) or not LOOP_NAME.fullmatch(name)
            or not isinstance(token, str) or not (loop := LOOP_SYMBOL.fullmatch(token))
            or not isinstance(members, list)):
        return None
    variable = loop[1]
    declared = [node for node in members if isinstance(node, dict) and node.get("kind") == "Genvar"]
    if len(declared) != 1 or declared[0].get("name") != variable:
        return None
    keys = ("source_file", "source_line", "source_column")
    anchor = tuple(declared[0].get(k) for k in keys)
    if not isinstance(anchor[0], str) or not anchor[0] or not all(type(v) is int and v > 0 for v in anchor[1:]):
        return None
    labels, values = {}, set()
    for block in members:
        if block is declared[0]:
            continue
        if not isinstance(block, dict) or block.get("kind") != "GenerateBlock":
            return None
        if block.get("isUninstantiated") is True:
            continue
        children = block.get("members")
        if (block.get("branchKind") != "LoopIteration" or block.get("name") != ""
                or block.get("isUninstantiated") is not False or not isinstance(children, list)):
            return None
        parameters = [n for n in children if isinstance(n, dict) and n.get("kind") == "Parameter"
                      and n.get("name") == variable]
        if len(parameters) != 1:
            return None
        binding = parameters[0]
        if (binding.get("type") != "integer" or binding.get("isLocal") is not True
                or binding.get("isPort") is not False or binding.get("isBody") is not True
                or "initializer" in binding or tuple(binding.get(k) for k in keys) != anchor):
            return None
        raw = binding.get("value")
        if not isinstance(raw, str) or not LOOP_VALUE.fullmatch(raw):
            return None
        value = int(raw)
        if not -(1 << 31) <= value < (1 << 31) or value in values:
            return None
        values.add(value)
        labels[id(block)] = f"{name}[{value}]"
    return labels


def instance_catalog(ast: dict[str, Any], *, iteration_paths=None):
    """Map AST object identity to (qualified path, lexical parent, scopes).

    Keep existing direct-instance paths and inactive-branch exclusion.
    Loop labels are kept only for arrays whose active scopes contain an instance.
    """
    catalog = {}
    seen_paths = set()
    budget = MAX_INSTANCE_MEMBERS

    def visit(members, owner=None, scopes=(), safe=True, depth=0, loop_labels=None):
        nonlocal budget
        if not isinstance(members, list):
            return
        budget -= len(members)
        if budget < 0 or depth > MAX_INSTANCE_DEPTH:
            raise ValueError("instance_identity_inventory_budget")
        for node in members:
            if not isinstance(node, dict) or node.get("isUninstantiated") is True:
                continue
            kind = node.get("kind")
            if kind == "Instance":
                name, body = node.get("name"), node.get("body")
                if not isinstance(name, str) or not name or not isinstance(body, dict):
                    raise ValueError("AST slang : Instance sans nom ou corps valide")
                if not safe or (scopes and not IDENT.fullmatch(name)):
                    raise ValueError("unproven_generate_instance_scope")
                path = ".".join((*((owner,) if owner else ()), *scopes, name))
                if path in seen_paths or id(node) in catalog:
                    raise ValueError(f"AST slang : chemin d'instance dupliqué : {path}")
                if len(catalog) >= MAX_INSTANCES:
                    raise ValueError("instance_identity_count_budget")
                seen_paths.add(path)
                catalog[id(node)] = (path, owner, scopes)
                visit(body.get("members"), path, (), True, depth+1)
            elif kind in CONTAINERS:
                if kind == "GenerateBlock":
                    iteration = loop_labels.get(id(node)) if loop_labels is not None else None
                    label = iteration or node.get("name")
                    good = iteration is not None or (isinstance(label, str) and IDENT.fullmatch(label) is not None)
                    visit(node.get("members"),owner,(*scopes,label) if good else scopes,
                          safe and good,depth+1)
                elif kind == "GenerateBlockArray":
                    labels = generate_iteration_labels(node) if safe else None
                    before = len(catalog)
                    visit(node.get("members"), owner, scopes, labels is not None, depth + 1, labels)
                    if iteration_paths is not None and labels and len(catalog) > before:
                        iteration_paths.update(labels)
                else:
                    # Generic Scope has no proven hierarchy semantics here.
                    visit(node.get("members"),owner,scopes,False,depth+1)
            elif kind == "InstanceArray":
                raise ValueError("unsupported_instance_array_identity")
    visit(ast.get("design",{}).get("members"))
    return catalog


def instance_path(catalog, node, parent):
    """Check the caller's lexical parent against the common identity."""
    row = catalog.get(id(node))
    if row is None or row[1] != parent:
        raise ValueError("instance_identity_owner_disagreement")
    return row[0]
