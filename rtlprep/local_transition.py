"""Binary boundary predictions for one isolated target, without internal execution claims."""
from .completeness_reference import digest
from .dynamic_conversion_candidates import require
from .sampled_nba import evaluate, read_bit
from .typed_layout import raw_layouts


def predicate(node, values, scalar, depth=0):
    require(isinstance(node, dict) and depth <= 8, "unsupported_predicate_depth")
    op = node.get("operator")
    if node.get("kind") == "binary":
        require(op in ("LogicalAnd", "LogicalOr"), "unsupported_binary_predicate")
        # Validate both operands, including a potentially masked unknown input.
        left = predicate(node.get("left"), values, scalar, depth + 1)
        right = predicate(node.get("right"), values, scalar, depth + 1)
        return left & right if op == "LogicalAnd" else left | right
    if node.get("kind") == "unary" and op == "LogicalNot":
        return 1 - predicate(node.get("operand"), values, scalar, depth + 1)
    return evaluate(node, values, scalar, depth)


def bind(record, flow, index):
    require(record["status"] == "isolated_assignment_population", "not_isolated")
    matches = [r for r in flow["items"] if r["target"] == record["target"]]
    require(len(matches) == 1 and digest(matches[0]) == record["flow_sha256"], "changed_flow")
    scalar = {k for k, v in raw_layouts(index).items() if v in ("logic", "bit")}
    item = matches[0]
    require(item["target"] in scalar and all(e["signal"] in scalar for e in item["events"]),
            "non_scalar_event_or_target")
    return item, scalar


def predict(bound, values):
    """Caller supplies stable binary boundary values on a qualified event."""
    item, scalar = bound
    prior = read_bit(values, item["target"])
    matched = []
    for i, path in enumerate(item["paths"]):
        enabled = True
        for guard in path["guards"]:
            require(guard.get("kind") == "if" and guard.get("branch") in ("then", "else"),
                    "unsupported_predicate_branch")
            test = predicate(guard["condition"], values, scalar)
            enabled &= test == int(guard["branch"] == "then")
        if enabled:
            matched.append((i, path))
    require(len(matched) == 1, "ambiguous_guard_partition")
    i, path = matched[0]
    writes = path["writes_in_execution_order"]
    require(len(writes) == path["write_count"] and len(writes) <= 1, "unsupported_writer_count")
    value = evaluate(writes[0]["rhs"], values, scalar) if writes else prior
    return {"pre": prior, "post": value, "path_index": i,
            "modeled_writer_line": writes[0]["source"]["line"] if writes else None}
