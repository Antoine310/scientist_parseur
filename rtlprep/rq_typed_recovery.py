"""Additional local binary position facts for previously refused sites only."""
from .array_dependencies import Unsupported
from .capture_omissions import at
from .completeness_delta import snapshot
from .completeness_reference import digest
from .constant_indices import evaluate, scope_constants
from .dynamic_conversion_candidates import require
from .rq_enrichment import binary_origins, selection, type_record
from .rq_indices import offsets
from .rq_links import addresses
from .typed_layout import Types

FAMILIES = {"conversion", "element_select", "range_select"}


def typed(raw, types, declared, evidence):
    resolved = types.resolve(raw)
    if resolved is None:
        return raw
    require(not types.truncated, "type_budget")
    current = raw
    while current != resolved:
        node = types.types[current]
        paths = declared.get(str(node["addr"]), [])
        require(len(paths) == 1, "type_identity")
        evidence.append(paths[0])
        current = node["baseType"] if node["kind"] == "EnumType" else node["target"]
    return resolved


def lexical(ast, path, instance, declared):
    constants, sources = {}, {}
    parent = path
    while parent.startswith(instance + "/"):
        parent, _, field = parent.rpartition("/")
        if not field.isdecimal() or not parent.endswith("/members"):
            continue
        members = at(ast, parent)
        for i, member in enumerate(members):
            if member.get("kind") != "Parameter":
                continue
            token = str(member["addr"])
            location = f"{parent}/{i}"
            if declared.get(token) == [location]:
                constants.update(scope_constants([member], instance_parameters=True))
                sources[token] = (location, member["type"])
    return constants, sources


def index_inputs(node, constants, sources):
    """Check symbol types before passing names and values to the evaluator."""
    used = []
    stack = [node]
    while stack:
        item = stack.pop()
        if item["kind"] == "NamedValue":
            token = item["symbol"].partition(" ")[0]
            require(token in constants and item["type"] == sources[token][1], "index_identity")
            used.append(sources[token][0])
        elif item["kind"] == "BinaryOp":
            stack.extend([item["right"], item["left"]])
        elif item["kind"] in ("Conversion", "SignedConversion"):
            stack.append(item["operand"])
    return used


def recover_one(ast, row, types, declared):
    path = row["ast_path"]
    node = at(ast, path)
    proof = []
    if node["kind"] == "Conversion":
        pair = {side: type_record(typed(src["type"], types, declared, proof))
                for side, src in (("source", node["operand"]), ("destination", node))}
        mapping = binary_origins(pair)
        require("refusal" not in mapping, mapping.get("refusal", "layout"))
        require(proof, "no_alias")
        return dict(evidence="binary_positions", types=pair, declarations=proof, **mapping)
    constants, sources = lexical(ast, path, row["instance_ast_path"], declared)
    raw = typed(node["value"]["type"], types, declared, proof)
    if node["kind"] == "ElementSelect":
        proof.extend(index_inputs(node["selector"], constants, sources))
        index = evaluate(node["selector"], constants)
        require(index is not None, "index_expression")
        stride, positions = offsets(raw, node["type"], [index])
        return dict(evidence="packed_element", index=index, stride=stride, offset=positions[0],
                    declarations=proof)
    require(node["kind"] == "RangeSelect", "unexpected_family")
    for field in ("left", "right"):
        proof.extend(index_inputs(node[field], constants, sources))
    result = selection(dict(node, value=dict(node["value"], type=raw)), constants)
    require("refusal" not in result, result.get("refusal", "range"))
    return dict(evidence="packed_range", declarations=proof, **result)


def recover(ast, report, baseline):
    rows = snapshot(report)
    ids = {k for k, row in rows.items() if row["representation"] == "unassessed"}
    prior, refused = baseline["facts"], baseline["refusals"]
    if (digest(sorted(ids)) != baseline["denominator"] or prior.keys() & refused.keys()
            or prior.keys() | refused.keys() != ids):
        raise ValueError("unmatched residual")
    types, declared = Types(ast), addresses(ast)
    facts, remaining = {}, {}
    for key in sorted(refused):
        if rows[key]["family"] in FAMILIES:
            try:
                facts[key] = recover_one(ast, rows[key], types, declared)
            except Unsupported as exc:
                remaining[key] = str(exc)
    return dict(configuration=report["configuration_id"], ast=report["ast_sha256"],
                baseline_sha256=digest(baseline), facts=facts, remaining=remaining)
