"""Binary whole-word NBA predictions conditional on one active process event."""
from .array_dependencies import Unsupported
from .bit_widths import integral_shape, width
from .capture_omissions import at
from .completeness_delta import snapshot
from .dynamic_conversion_candidates import require
from .instance_identity import instance_catalog
from .integral_conversion_chains import literal_bits
from .local_transition import predicate
from .local_writers import isolate
from .symbols import SignalResolver
from .typed_layout import raw_layouts


def parameter_source(rhs, members, identities, layout):
    token = rhs.get("symbol")
    require(isinstance(token, str) and token.count(" ") == 1, "invalid_parameter_reference")
    addr, name = token.split(" ")
    matches = [m for m in members if str(m.get("addr")) == addr]
    require(len(matches) == 1 and addr.isdecimal(), "ambiguous_local_parameter")
    param = matches[0]
    init = param.get("initializer")
    require(param["kind"] == "Parameter" and param["name"] == name and param.get("isPort") is True
            and param.get("isLocal") is False and param.get("isBody") is False
            and isinstance(init, dict) and param["type"] == rhs["type"] == init.get("type")
            and id(param) in identities, "unqualified_parameter")
    bits = literal_bits(param.get("value"), layout)
    require(bits == literal_bits(init.get("constant"), layout), "parameter_value_mismatch")
    if "constant" in rhs:
        require(bits == literal_bits(rhs["constant"], layout), "parameter_reference_mismatch")
    return {"constant": sum(int(b) << i for i, b in enumerate(bits)), "parameter_id": identities[id(param)]}


def compile_vectors(ast, report, index, flow, *, parameters=False):
    rows = snapshot(report)
    population = isolate(ast, report, index, flow, vectors=True)
    catalog, resolver = instance_catalog(ast), SignalResolver(ast, index)
    types = raw_layouts(index)
    identities = {id(at(ast, r["ast_path"])): key for key, r in rows.items()
                  if parameters and r["family"] == "parameter" and not r["outside_reason"]}
    for record in population["items"]:
        if record["status"] == "refused":
            continue
        target = record["target"]
        item, = [r for r in flow["items"] if r["target"] == target]
        layout = integral_shape(types[target])
        sources = {}
        try:
            for key in record["writes"]:
                row = rows[key]
                owner = catalog[id(at(ast, row["instance_ast_path"]))][0]
                rhs = at(ast, row["ast_path"])["right"]
                require(rhs.get("type") == types[target], "vector_rhs_type")
                if rhs["kind"] in ("IntegerLiteral", "UnbasedUnsizedIntegerLiteral"):
                    bits = literal_bits(rhs["value"], layout)
                    source = {"constant": sum(int(b) << i for i, b in enumerate(bits))}
                else:
                    require(rhs["kind"] == "NamedValue", "vector_rhs_form")
                    name = resolver.resolve_exact(owner, rhs)
                    if name is None and parameters:
                        body = at(ast, row["instance_ast_path"])["body"]
                        source = parameter_source(rhs, body["members"], identities, layout)
                    else:
                        require(name is not None, "unresolved_vector_source")
                        require(types.get(name) == types[target], "vector_source_type")
                        source = {"signal": name}
                sources[row["source"]["line"]] = {"id": key, **source}
            paths = []
            for p in item["paths"]:
                writes = p["writes_in_execution_order"]
                require(len(writes) == p["write_count"] <= 1, "multiple_vector_writes")
                paths.append({"guards": p["guards"], "write": sources[writes[0]["source"]["line"]] if writes else None})
            record.update(status="conditional_word_model", width=width(layout), paths=paths,
                          edge_sensitivity=item["events"])
        except Unsupported as exc:
            record.update(status="refused", reason=str(exc))
    population["scalar_signals"] = sorted(k for k, v in types.items() if v in ("logic", "bit"))
    population["scope"] = "binary_whole_words_on_process_activation"
    return population


def word(value, size):
    require(type(value) is int and 0 <= value < 1 << size, "missing_or_invalid_word")
    return value


def word_guard(node, values, scalar):
    """Bitwise inversion is Boolean only on a proven one-bit operand here."""
    if isinstance(node, dict) and node.get("kind") == "unary" and node.get("operator") == "BitwiseNot":
        operand = node.get("operand")
        require(isinstance(operand, dict) and operand.get("kind") == "signal"
                and operand.get("path") in scalar, "not_scalar_inversion")
        return 1 - predicate(operand, values, scalar)
    return predicate(node, values, scalar)


def predict_word(population, target, values):
    matches = [r for r in population["items"] if r["target"] == target]
    require(len(matches) == 1 and matches[0]["status"] == "conditional_word_model", "unavailable_word_model")
    record = matches[0]
    scalar = set(population["scalar_signals"])
    selected = []
    for path in record["paths"]:
        enabled = True
        for guard in path["guards"]:
            require(guard["kind"] == "if" and guard["branch"] in ("then", "else"), "unsupported_guard")
            enabled &= word_guard(guard["condition"], values, scalar) == int(guard["branch"] == "then")
        if enabled:
            selected.append(path["write"])
    require(len(selected) == 1, "ambiguous_word_path")
    write, = selected
    size = record["width"]
    prior = word(values.get(target), size)
    if write is None:
        return {"post": prior, "writer": None}
    value = write["constant"] if "constant" in write else values.get(write["signal"])
    return {"post": word(value, size), "writer": write["id"]}
