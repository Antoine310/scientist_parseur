"""Generate identities independent of physical expression receipts."""
from collections import defaultdict

from .native_spans import project, require

FAMILIES = ("generate_loop", "generate_scope", "generate_iteration", "procedural_loop", "call",
            "concatenation", "replication", "assignment_pattern")


def describe(family, node, syntax, locate):
    kind = syntax.kind.name
    if family == "call":
        require(kind in ("InvocationExpression", "SystemName"), "call_shape")
        token = syntax.left.getLastToken() if kind == "InvocationExpression" else syntax.getLastToken()
        require(token.rawText == node.subroutineName, "callee")
        return dict(callee=node.subroutineName)
    if family == "generate_loop":
        require(kind == "LoopGenerate" and syntax.identifier.rawText == node.loopVariable.name,
                "loop_variable")
        return dict(variable=node.loopVariable.name)
    if family in ("generate_scope", "generate_iteration"):
        return dict(branch=node.branchKind.name, syntax=kind)
    allowed = {"procedural_loop": ("ForLoopStatement", "WhileLoopStatement", "RepeatLoopStatement"),
               "concatenation": ("ConcatenationExpression",),
               "replication": ("MultipleConcatenationExpression",),
               "assignment_pattern": ("AssignmentPatternExpression",)}
    require(kind in allowed[family], "construct_shape")
    return dict(syntax=kind)


def constructs(design, root, reference):
    from pyslang import ast
    loops, parameters, links = {}, {}, defaultdict(list)

    def visit(path, slot, family, node):
        if family == "generate_loop":
            if not node.valid or node.loopVariable is None:
                raise ValueError("invalid loop")
            for entry in node.entries:
                if entry.isUninstantiated:
                    continue
                key = path, entry
                if key in loops:
                    raise ValueError("duplicate loop entry")
                loops[key] = slot, node.loopVariable.name
        elif family == "generate_iteration":
            loop, name = loops.pop((path, node))
            local = [s for s in node if isinstance(s, ast.ParameterSymbol) and s.name == name
                     and s.isLocalParam and s.syntax and s.syntax.kind.name == "IdentifierName"]
            if len(local) != 1 or node.arrayIndex is None or node.arrayIndex.hasUnknown:
                raise ValueError("unresolved iteration")
            parameters[path, local[0]] = loop, slot, name, int(node.arrayIndex)
        elif family == "parameter" and (path, node) in parameters:
            loop, iteration, name, index = parameters.pop((path, node))
            if node.value.hasUnknown() or int(node.value.value) != index:
                raise ValueError("iteration value mismatch")
            links[path].append(dict(loop=loop, iteration=iteration, parameter=slot, name=name, index=index))

    result = project(design, root, reference, FAMILIES, describe, "native_constructs_v1", observe=visit)
    if loops or parameters:
        raise ValueError("incomplete iteration traversal")
    result["links"] = dict(links)
    return result
