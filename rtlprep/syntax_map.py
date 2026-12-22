"""One processed syntax forest per configuration, with distinct per-instance links."""
from collections import Counter, defaultdict
from pathlib import Path

from .native_census import census
from .native_ledger import require

SCHEMA = "sv_syntax_map_v1"
NO_SYNTAX, DETACHED = -2, -1
MAX_EVENTS = 4_000_000


def forest(trees, manager, root: Path, names: list) -> tuple:
    """Preorder node indices and half-open token intervals, including empty placeholders."""
    from pyslang.parsing import Token
    files = {f: i for i, f in enumerate(names)}
    buffers, indices, nodes, tokens = {}, {}, [], []

    def address(loc):
        if not manager.isFileLoc(loc):
            return None
        if loc.buffer not in buffers:
            path = Path(manager.getFullPath(loc.buffer)).resolve()
            buffers[loc.buffer] = files.get(path.relative_to(root).as_posix()) if path.is_relative_to(root) else None
        file = buffers[loc.buffer]
        return [file, loc.offset] if file is not None else None

    def append(token):
        require(not token.isMissing, "missing syntax token")
        loc = token.location
        source, expanded = None, None
        if not token.rawText:
            origin = "empty"
        elif manager.isMacroLoc(loc):
            origin = "macro"
            source = address(manager.getFullyOriginalLoc(loc))
            expanded = address(manager.getFullyExpandedLoc(loc))
        else:
            origin, source = "file", address(loc)
            require(source is not None, "unknown physical origin")
        tokens.append([token.kind.name, token.rawText, origin, source, expanded])

    for tree in trees:
        stack = [(tree.root, None, 0)]
        while stack:
            part, parent, depth = stack.pop()
            if part is None:
                nodes[parent][3] = len(tokens)
                continue
            require(depth <= 1024 and len(nodes)+len(tokens) < MAX_EVENTS, "syntax map budget")
            if isinstance(part, Token):
                append(part)
                continue
            require(part not in indices, "duplicate syntax identity")
            i = len(nodes)
            indices[part] = i
            nodes.append([part.kind.name, parent, len(tokens), None])
            stack.append((None, i, depth))
            stack.extend((child, i, depth+1) for child in reversed(list(part)) if child is not None)
    return nodes, tokens, indices


def build(design, root: Path) -> dict:
    """A link names the syntax exposed by slang, not a proof of semantic equivalence."""
    nodes, tokens, indices = [], [], {}
    links, outside = defaultdict(list), defaultdict(list)
    implicit, names, compounds = defaultdict(dict), defaultdict(dict), {}

    def start(trees, manager, names):
        nonlocal nodes, tokens, indices
        nodes, tokens, indices = forest(trees, manager, Path(root).resolve(), names)

    def link(node):
        syntax = getattr(node, "syntax", None)
        return NO_SYNTAX if syntax is None else indices.get(syntax, DETACHED)

    def named(owner, slot, family, node):
        require(len(links[owner]) == slot, "non-contiguous owner")
        index = link(node)
        links[owner].append(index)
        if family == "assignment" and node.isCompound:
            generated = []

            def collect(child):
                if child.kind.name == "BinaryOp" and child.syntax is None:
                    generated.append(child)

            node.right.visit(collect)
            if len(generated) == 1:
                compounds[owner, generated[0]] = slot
        if index != NO_SYNTAX or node is None:
            return
        if family == "instance":
            value = [family, node.hierarchicalPath, node.definition.name]
        elif family == "variable":
            value = [family, node.name, int(node.flags)]
        elif family == "call":
            value = [family, node.subroutineName, len(node.arguments)]
        elif family == "binary_operator":
            value = [family, node.op.name]
        else:
            return
        fact = dict(identity=value)
        if (owner, node) in compounds:
            fact["compound_assignment"] = compounds.pop((owner, node))
        implicit[owner][str(slot)] = fact

    def other(owner, node, role):
        index = link(node)
        if node.kind.name == "NamedValue" and index == NO_SYNTAX:
            symbol = node.symbol
            names[owner][str(len(outside[owner]))] = [
                "name", symbol.kind.name, symbol.name, symbol.hierarchicalPath]
        outside[owner].append([node.kind.name, role, index])

    ref = census(design, root, observe=named, observe_trees=start, observe_other=other)
    ref.pop("source_fingerprint")
    require(links.keys() == ref["instances"].keys(), "missing instance")
    return dict(schema=SCHEMA, configuration_id=ref["configuration_id"],
                population_sha256=ref["population_sha256"], census=ref, nodes=nodes, tokens=tokens,
                links=dict(links), outside={o: outside[o] for o in links},
                implicit=dict(implicit), names=dict(names),
                origins=dict(Counter(t[2] for t in tokens)))


def lookup(data: dict, owner: str, ordinal: int, *, outside: bool = False) -> dict:
    """Local query by immutable ordinal. Never use a negative value as a node index."""
    require(data["schema"] == SCHEMA and type(ordinal) is int and ordinal >= 0
            and type(outside) is bool, "invalid syntax query")
    rows = data["outside" if outside else "links"].get(owner, [])
    require(ordinal < len(rows), "unknown occurrence")
    if outside:
        family, role, index = rows[ordinal]
    else:
        family, role, _ = data["census"]["instances"][owner]["sites"][ordinal]
        index = rows[ordinal]
    result = dict(instance=owner, ordinal=ordinal, outside=outside, family=family, role=role,
                  configuration_id=data["configuration_id"], population_sha256=data["population_sha256"])
    require(type(index) is int and NO_SYNTAX <= index < len(data["nodes"]), "bad syntax link")
    if index < 0:
        if outside:
            result["resolved"] = data.get("names", {}).get(owner, {}).get(str(ordinal))
        else:
            result["implicit"] = data.get("implicit", {}).get(owner, {}).get(str(ordinal))
            result["receipts"] = data.get("supplement", {}).get(owner, {}).get(str(ordinal), {})
        return dict(result, status="no_syntax" if index == NO_SYNTAX else "detached")
    kind, parent, begin, end = data["nodes"][index]
    require(0 <= begin <= end <= len(data["tokens"]), "bad token interval")
    return dict(result, status="linked", node=index, kind=kind, parent=parent,
                tokens=data["tokens"][begin:end])
