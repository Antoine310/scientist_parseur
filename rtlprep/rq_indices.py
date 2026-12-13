"""Recover declared packed indices and their active lexical context."""
from .array_dependencies import layout
from .capture_omissions import at
from .constant_indices import integer_value
from .dynamic_conversion_candidates import require
from .instance_identity import generate_iteration_labels
from .function_dependencies import identity, link


def declaration(ast, ref, declared):
    token = link(ref.get("symbol"))
    require(ref.get("kind") == "NamedValue" and token, "not_named")
    paths = declared.get(token[0], [])
    require(len(paths) == 1, "ambiguous_address")
    node = at(ast, paths[0])
    require(identity(node) == token and node["type"] == ref["type"], "name_or_type")
    return paths[0], node


def offsets(raw, output, indices):
    shape = layout(raw)
    require(shape and len(shape[1]) in (1, 2) and not shape[2], "packed_shape")
    domain, dims, _ = shape
    left, right = dims[0]
    expected, stride = domain, 1
    if len(dims) == 2:
        hi, lo = dims[1]
        expected += f"[{hi}:{lo}]"
        stride = abs(hi-lo)+1
    require(output == expected, "element_type")
    require(indices and all(type(i) is int and min(left, right) <= i <= max(left, right)
                            for i in indices), "index_bounds")
    return stride, [abs(i-right)*stride for i in indices]


def element(ast, path, declared, orders):
    node = at(ast, path)
    base_path, base = declaration(ast, node["value"], declared)
    require(base["kind"] in ("Net", "Variable", "Parameter")
            and path.startswith(base_path.rsplit("/members/", 1)[0]+"/"), "base_scope")
    ref = node["selector"]
    index_path, decl = declaration(ast, ref, declared)
    if decl["kind"] == "Parameter":
        value = integer_value(decl.get("value"))
        require(value is not None and decl.get("isLocal") is True
                and value == integer_value(ref.get("constant"))
                and path.startswith(index_path.rsplit("/members/", 1)[0]+"/"), "index_scope")
        indices, mode = [value], "elaborated"
    else:
        matches = [v for v in orders.values() if "loop" in v and path.startswith(v["loop"]+"/body/")
                   and v["iterator"] == list(identity(decl))]
        require(decl["kind"] == "Variable" and len(matches) == 1 and "constant" not in ref, "iterator")
        indices, mode = matches[0]["potential_order"], "potential_iterations"
    stride, positions = offsets(base["type"], node["type"], indices)
    return dict(evidence=mode, base=base_path, selector=index_path, signal=base["name"],
                indices=indices, element_width=stride, offsets_lsb=positions)


def generated(ast, path, declared):
    node = at(ast, path)
    if node["kind"] == "GenerateBlock" and node["branchKind"] != "LoopIteration":
        branch = node["branchKind"]
        value = integer_value(node.get("conditionExpression", {}).get("constant"))
        require(branch in ("IfTrue", "IfFalse") and value == int(branch == "IfTrue")
                and node.get("isUninstantiated") is False, "branch")
        return dict(evidence="active_generate", scope=node["name"], branch=branch, condition=value)
    loop_path = path if node["kind"] == "GenerateBlockArray" else path.rsplit("/members/", 1)[0]
    loop = at(ast, loop_path)
    token = link(loop.get("loopVariable"))
    require(loop["kind"] == "GenerateBlockArray" and token, "generate_owner")
    # Slang serializes the loop control symbol separately from the genvar declaration.
    labels = generate_iteration_labels(loop)
    require(labels and link(loop.get("stopExpression", {}).get("left", {}).get("symbol")) == token
            and link(loop.get("iterExpression", {}).get("operand", {}).get("symbol")) == token,
            "loop_control_identity")
    members = loop["members"]
    index, = [i for i, member in enumerate(members) if member["kind"] == "Genvar"]
    genvar = f"{loop_path}/members/{index}"
    require(declared.get(str(members[index]["addr"])) == [genvar], "genvar_declaration")
    iterations = {f"{loop_path}/members/{i}": labels[id(child)]
                  for i, child in enumerate(members) if id(child) in labels}
    require(path in (genvar, loop_path) or path in iterations, "unrelated_site")
    return dict(evidence="generate_members", loop=loop_path, genvar=genvar, iterations=iterations)
