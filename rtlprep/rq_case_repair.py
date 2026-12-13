"""Restore ordered case labels without growing the historical guard tree."""
from .array_dependencies import Unsupported
from .bit_widths import integral_shape, width
from .capture_omissions import at
from .completeness_delta import snapshot
from .completeness_reference import digest
from .dynamic_conversion_candidates import require
from .rq_cases import arm_for
from .rq_control import descendants
from .rq_links import addresses
from .rq_residual import word


def label(ast, node, declared):
    cast = node["kind"] == "Conversion"
    leaf = node["operand"] if cast else node
    if leaf["kind"] == "IntegerLiteral":
        raw = leaf["value"]
        bits, digits = word(raw, leaf["type"])
        view = dict(kind="literal", literal_kind="IntegerLiteral", value=raw)
        fields = {}
    else:
        require(leaf["kind"] == "NamedValue", "unsupported_label")
        addr, _, name = leaf["symbol"].partition(" ")
        paths = declared.get(addr, [])
        require(len(paths) == 1, "ambiguous_reference")
        decl = at(ast, paths[0])
        require(decl["kind"] == "EnumValue" and decl["name"] == name, "enum_identity")
        bits, digits = word(decl["value"], leaf["type"])
        view = dict(kind="constant_reference", name=name)
        fields = dict(name=name, declaration=paths[0])
    if cast:
        shape = integral_shape(node["type"])
        require(shape and width(shape) == bits, "cast_width")
        view = dict(kind="conversion", ast_kind="Conversion", operand=view)
    for expr in (leaf, node):
        if "constant" in expr:
            require(word(expr["constant"], expr["type"]) == (bits, digits), "constant_disagreement")
    return dict(width=bits, value=int(digits, 16), conversion=cast, **fields), view


def restore(ast, nodes, prefix, declared):
    require(0 < len(prefix) < len(nodes) <= 1024, "label_budget_or_length")
    result = []
    for i, node in enumerate(nodes):
        fact, view = label(ast, node, declared)
        if i < len(prefix):
            require(view == prefix[i], "different_prefix")
        result.append(fact)
    return result


def repair(ast, report, graph):
    rows = snapshot(report)
    declared = addresses(ast)
    arms, links, refusals = {}, {}, {}
    for key, writes in descendants(rows).items():
        row = rows[key]
        if row["family"] != "case":
            continue
        path = row["ast_path"]
        control = at(ast, path)
        for write, slot in writes:
            site = rows[write]
            locs = site["locators"]
            if len(locs) != 1 or locs[0]["view"] != "graph" or slot < 0:
                continue
            base = locs[0]["pointer"]
            guards = at(graph, base).get("guards", [])
            if slot >= len(guards) or guards[slot]["kind"] != "case":
                continue
            guard = guards[slot]
            arm, nodes = arm_for(control, site["ast_path"][len(path)+1:])
            prefix = guard["labels"]
            if len(prefix) == len(nodes):
                continue
            pointer = f"{base}/guards/{slot}"
            try:
                require(guard.get("branch") == "item" and arm != "default"
                        and guard["comparison"] == control["condition"] == "Normal", "case_shape")
                token = digest([key, arm])
                if token not in arms:
                    labels = restore(ast, nodes, prefix, declared)
                    arms[token] = dict(case_id=key, arm=arm, labels=labels, source=row["source"],
                                       line=nodes[0]["source_line_start"], prefix_sha256=digest(prefix),
                                       ast_path=f"{path}/items/{arm}/expressions")
                require(arms[token]["prefix_sha256"] == digest(prefix), "inconsistent_copy")
                if pointer in links:
                    raise ValueError("ambiguous guard location")
                links[pointer] = dict(arm=token, assignment=write, prefix=len(prefix))
            except Unsupported as exc:
                refusals[pointer] = str(exc)
    return dict(schema="case_labels_v1", configuration=report["configuration_id"],
                ast=report["ast_sha256"], population=report["reference_population_sha256"],
                graph=report["views"]["graph"]["sha256"], arms=arms, links=links, refusals=refusals)


def complete_labels(graph, table, pointer):
    """Resolve an exact guard pointer in the same audited graph."""
    link = table["links"][pointer]
    arm = table["arms"][link["arm"]]
    guard = at(graph, pointer)
    require(guard["kind"] == "case" and guard["comparison"] == "Normal"
            and guard["branch"] == "item" and len(guard["labels"]) == link["prefix"]
            and digest(guard["labels"]) == arm["prefix_sha256"], "changed_guard")
    return arm["labels"]
