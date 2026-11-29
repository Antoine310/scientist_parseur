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


def instance_catalog(ast: dict[str, Any]):
    """Map AST object identity to (qualified path, lexical parent, scopes).

    Keep existing direct-instance paths and inactive-branch exclusion.
    An unnamed array iteration has no proven scope label in this version.
    """
    catalog = {}
    seen_paths = set()
    budget = MAX_INSTANCE_MEMBERS

    def visit(members, owner=None, scopes=(), safe=True, depth=0):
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
                    label = node.get("name")
                    good = isinstance(label,str) and IDENT.fullmatch(label) is not None
                    visit(node.get("members"),owner,(*scopes,label) if good else scopes,
                          safe and good,depth+1)
                elif kind == "GenerateBlockArray":
                    # Slang 12.1 loop children have empty names; an iteration
                    # identity must not be guessed from enumeration order.
                    visit(node.get("members"),owner,scopes,False,depth+1)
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
