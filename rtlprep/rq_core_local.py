"""Orthogonal source retrieval and local facts, beside frozen view verdicts."""
from collections import Counter
from pathlib import Path
from math import prod
import re

from .array_dependencies import Unsupported, layout
from .capture_omissions import at
from .completeness_delta import snapshot
from .completeness_reference import digest
from .constant_indices import integer_value
from .dynamic_conversion_candidates import require
from .rq_core_fields import anchor, source_lines
from .rq_enrichment import binary_origins, conversion, selection
from .rq_evaluate import folded
from .rq_indices import generated, offsets, declaration
from .rq_links import addresses
from .rq_population import reconcile
from .rq_residual import parameter
from .typed_layout import Types


def fragment(lines, source, node):
    """Use one-based byte columns, end exclusive. Never stretch a point anchor."""
    if not source or not anchor(lines, source):
        return None
    name, start, col = source["file"], source["line"], source["column"]
    end, stop = node.get("source_line_end"), node.get("source_column_end")
    raw = node.get("source_file_start")
    if (not raw or raw != node.get("source_file_end") or
            Path(raw).parts[-len(Path(name).parts):] != Path(name).parts or
            (start, col) != (node.get("source_line_start"), node.get("source_column_start")) or
            not all(type(v) is int and v > 0 for v in (col, end, stop))):
        return None
    data = lines[name]
    if (not start <= end <= min(start + 128, len(data)) or col > len(data[start-1])+1
            or stop > len(data[end-1])+1 or (start, col) >= (end, stop)):
        return None
    parts = data[start-1:end]
    parts[0] = parts[0][col-1:]
    parts[-1] = parts[-1][:stop-col if start == end else stop-1]
    text = b"\n".join(parts)
    if not text.strip() or len(text) > 8192:
        return None
    return dict(end_line=end, end_column=stop, text=text.decode("utf-8"))


def iteration_facts(loop):
    """Check serialized unit-step iterations without guessing a genvar declaration."""
    token = loop["loopVariable"]
    stop, step = loop["stopExpression"], loop["iterExpression"]
    start = integer_value(loop["initialExpression"].get("constant"))
    require(start is not None and stop.get("op") == "LessThan" and step.get("op") == "Postincrement"
            and stop["left"].get("symbol") == step["operand"].get("symbol") == token, "loop_control")
    name = token.split(" ", 1)[1]
    result = {}
    for i, block in enumerate(loop["members"]):
        if block["kind"] == "Genvar":
            continue
        require(block.get("branchKind") == "LoopIteration"
                and block.get("isUninstantiated") is False, "iteration")
        params = [(j, p) for j, p in enumerate(block["members"])
                  if p.get("kind") == "Parameter" and p["name"] == name]
        require(len(params) == 1, "iteration_parameter")
        j, p = params[0]
        value = integer_value(p.get("value"))
        require(p["type"] == "integer" and p.get("isLocal") is True and p.get("isPort") is False
                and "initializer" not in p and value == start + len(result), "iteration_sequence")
        result[str(i)] = dict(parameter_slot=j, value=value)
    require(result, "empty_loop")
    return result


def packed_alias(target):
    require(isinstance(target, str) and len(target) <= 8192, "alias_size")
    match = re.fullmatch(r"struct packed\{([^{}]+);\}[a-zA-Z_$][\w$]*[.]s\$[0-9]+", target)
    require(match, "alias_shape")
    fields, offset = {}, 0
    for field in reversed(match[1].split(";")):
        raw, _, name = field.rpartition(" ")
        shape = layout(raw)
        require(re.fullmatch(r"[a-zA-Z_$][\w$]*", name) and name not in fields
                and shape and not shape[2], "alias_member")
        size = prod(abs(a-b)+1 for a, b in shape[1])
        fields[name] = dict(width=size, offset=offset)
        offset += size
        require(offset <= 65536, "alias_width")
    return dict(evidence="packed_alias", width=offset, fields=fields)


def local_fact(ast, row, declared, types):
    path = row["ast_path"]
    node = at(ast, path)
    kind = node["kind"]
    if kind == "TypeAlias":
        return packed_alias(node["target"])
    if kind == "Parameter":
        return parameter(ast, path, declared)
    if kind == "GenerateBlockArray":
        return dict(evidence="iteration_sequence", members=iteration_facts(node))
    if kind == "GenerateBlock" and node["branchKind"] == "LoopIteration":
        owner, slot = path.rsplit("/members/", 1)
        return dict(evidence="iteration_value", owner=owner, **iteration_facts(at(ast, owner))[slot])
    if kind == "GenerateBlock":
        return generated(ast, path, declared)
    if kind == "Genvar":
        require(declared.get(str(node["addr"])) == [path], "genvar_identity")
        return dict(evidence="genvar_declaration", name=node["name"])
    if kind == "Conversion":
        pair = conversion(node)
        mapping = binary_origins(pair)
        require("refusal" not in mapping, mapping.get("refusal", "conversion"))
        return dict(evidence="binary_positions", types=pair, **mapping)
    if kind == "RangeSelect":
        result = selection(node, {})
        require("refusal" not in result, result.get("refusal", "range"))
        return dict(evidence="packed_range", **result)
    if kind == "ElementSelect":
        selector = node["selector"]
        if selector["kind"] == "IntegerLiteral":
            index = integer_value(selector["value"])
        elif selector["kind"] == "NamedValue":
            _, param = declaration(ast, selector, declared)
            require(param["kind"] == "Parameter", "runtime_selector")
            index = integer_value(param.get("value"))
        else:
            raise Unsupported("selector_expression")
        require(index is not None and index == integer_value(selector.get("constant")), "index_constant")
        stride, positions = offsets(node["value"]["type"], node["type"], [index])
        return dict(evidence="packed_element", index=index, stride=stride, offset=positions[0])
    if kind in ("BinaryOp", "UnaryOp", "Call", "Replication", "Concatenation"):
        return folded(ast, path, row["instance_ast_path"], declared, types)
    raise Unsupported("no_local_contract")


def recover(ast, report, baseline, root):
    rows = snapshot(report)
    reconcile(report, {k: baseline[k] for k in (
        "configuration", "population", "ast", "denominator", "items", "families")})
    lines = source_lines(root, report["configuration"]["opened_files_sha256"])
    declared, types = addresses(ast), Types(ast)
    # Enum values without an explicit type cannot enter the typed evaluator.
    declared = {address: paths for address, paths in declared.items()
                if len(paths) == 1 and ("type" in at(ast, paths[0])
                                        or at(ast, paths[0])["kind"] in ("Genvar", "Subroutine"))}
    facts, fragments, refusals, matrix = {}, {}, {}, Counter()
    for key, old in baseline["items"].items():
        row = rows[key]
        node = at(ast, row["ast_path"])
        if node["kind"] != row["ast_kind"] or old["line_sha256"] != anchor(lines, row["source"]):
            raise ValueError("unmatched anchor or AST kind")
        part = fragment(lines, row["source"], node)
        if part:
            fragments[key] = part
        try:
            facts[key] = local_fact(ast, row, declared, types)
        except Unsupported as exc:
            refusals[key] = str(exc)
        matrix[row["family"], old["status"], key in fragments, key in facts] += 1
    return dict(baseline_sha256=digest(baseline), denominator=baseline["denominator"],
                facts=facts, fragments=fragments, refusals=refusals,
                cells=[dict(family=f, view=v, fragment=b, local=c, count=n)
                       for (f, v, b, c), n in sorted(matrix.items())])
