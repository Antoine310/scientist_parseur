"""Independent, bounded census of occurrences in a serialized Slang elaboration."""
from collections import Counter
import json
from hashlib import sha256

# Explicit families of the v1 denominator. Unmapped kinds remain visible.
FAMILIES = {
    "Instance": "instance", "InstanceArray": "instance_array",
    "GenerateBlockArray": "generate_loop", "GenerateBlock": "generate_scope",
    "Variable": "variable", "Net": "net", "Port": "port",
    "Parameter": "parameter", "TypeAlias": "type_alias", "Genvar": "genvar",
    "Subroutine": "subroutine", "Function": "subroutine", "Task": "subroutine",
    "ProceduralBlock": "process", "Assignment": "assignment",
    "Conditional": "conditional", "Case": "case", "ForLoop": "procedural_loop",
    "WhileLoop": "procedural_loop", "RepeatLoop": "procedural_loop",
    "SignalEvent": "signal_event", "ImplicitEvent": "implicit_event",
    "Conversion": "conversion", "Call": "call", "ElementSelect": "element_select",
    "RangeSelect": "range_select", "Concatenation": "concatenation",
    "Replication": "replication", "UnaryOp": "unary_operator", "BinaryOp": "binary_operator",
    "ConditionalOp": "conditional_operator", "MemberAccess": "member_access",
    "StructuredAssignmentPattern": "assignment_pattern", "SimpleAssignmentPattern": "assignment_pattern",
}
METADATA = frozenset({"type", "definition", "internalSymbol"})
MAX_OCCURRENCES = 100_000


def digest(data):
    raw = json.dumps(data, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    return sha256(raw.encode()).hexdigest()


def anchor(node, normalize):
    filename = node.get("source_file_start", node.get("source_file"))
    line = node.get("source_line_start", node.get("source_line"))
    column = node.get("source_column_start", node.get("source_column"))
    if not isinstance(filename, str) or type(line) is not int or line < 1:
        return None
    return {"file": normalize(filename), "line": line, "column": column}


def inventory(ast, top, configuration_id, normalize):
    design = ast.get("design")
    if (not isinstance(design, dict) or design.get("kind") != "Root"
            or not isinstance(design.get("members"), list)):
        raise ValueError("invalid completeness AST root")
    top_rows = [node for node in design["members"] if isinstance(node, dict) and node.get("kind") == "Instance"]
    if len(top_rows) != 1 or top_rows[0].get("name") != top:
        raise ValueError("completeness requires exactly the configured top")
    rows, objects, unmapped, opaque = [], {}, Counter(), []
    stack = [(design, "/design", None, None, False, None)]
    while stack:
        node, path, owner, exclusion, connection_entry, parent_kind = stack.pop()
        if isinstance(node, list):
            stack.extend((v, f"{path}/{i}", owner, exclusion, connection_entry, parent_kind)
                         for i, v in reversed(list(enumerate(node))) if isinstance(v, (dict, list)))
            continue
        kind = node.get("kind")
        if node.get("isUninstantiated") is True:
            exclusion = "inactive_elaboration_branch"
        if kind == "Instance":
            owner = path
            if not isinstance(node.get("body"), dict):
                opaque.append({"ast_path": path, "reason": "unexpanded_instance_body"})
        family = "connection" if connection_entry else FAMILIES.get(kind)
        if kind == "GenerateBlock" and node.get("branchKind") == "LoopIteration":
            family = "generate_iteration"
        if kind == "Port" and parent_kind == "connection":
            family = None  # The repeated port declaration belongs to its instance body.
        if family is not None:
            reason = exclusion
            if kind == "Assignment" and parent_kind == "connection":
                reason = reason or "serialized_output_port_adapter"
            if owner is None:
                reason = reason or "outside_configured_instance_tree"
            source = anchor(node.get("expr", {}) if connection_entry and isinstance(node.get("expr"), dict)
                            else node, normalize)
            row = {"id": digest([configuration_id, path, family]), "family": family,
                   "ast_path": path, "instance_ast_path": owner, "source": source, "ast_kind": kind,
                   "outside_reason": reason}
            if id(node) in objects:
                raise ValueError("the same AST object occurs at multiple reference pointers")
            rows.append(row)
            objects[id(node)] = row["id"]
            if len(rows) > MAX_OCCURRENCES:
                raise ValueError("completeness occurrence budget exceeded")
        elif isinstance(kind, str) and parent_kind != "connection":
            unmapped[kind] += 1
        for key in reversed(sorted(node.keys() - METADATA)):
            value = node[key]
            if not isinstance(value, (dict, list)) or (connection_entry and key == "port"):
                continue
            escaped = key.replace("~", "~0").replace("/", "~1")
            child_exclusion = exclusion
            if kind == "GenerateBlockArray" and key in ("initialExpression", "stopExpression", "iterExpression"):
                child_exclusion = exclusion or "elaboration_time_generate_control"
            stack.append((value, f"{path}/{escaped}", owner, child_exclusion,
                          kind == "Instance" and key == "connections", "connection" if connection_entry else kind))
    return rows, objects, dict(sorted(unmapped.items())), opaque
