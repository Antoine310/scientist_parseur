"""Local positional copies between exact named signals of identical integral type."""

from collections import Counter

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import endpoint, require
from .non_selection_inventory import audit_non_selection_inventory
from .state_conversion_candidates import domain
from .symbols import SignalResolver
from .typed_layout import raw_layouts


MAX_POSITION_PAIRS = 32768


def expand(node, context, resolve, raw):
    lhs, rhs = node["left"], node["right"]
    require(lhs.get("kind") == "NamedValue", "not_named_copy_target")
    require(rhs.get("kind") == "NamedValue", "not_direct_named_copy")
    typ = lhs.get("type")
    require(typ == rhs.get("type") == node.get("type"), "copy_type_disagreement")
    require(domain(typ) in ("bit", "logic"), "not_packed_integral_copy")
    require(node.get("kind") == "Assignment" and node.get("op") is None
            and node.get("timingControl") is None and type(node.get("isNonBlocking")) is bool,
            "unsupported_copy_assignment")
    nonblocking = node["isNonBlocking"]
    require(context in ("continuous", "AlwaysComb", "AlwaysFF", "AlwaysLatch")
            and (context != "continuous" or not nonblocking), "unsupported_copy_context")
    source = endpoint(rhs, resolve, raw)
    target = endpoint(lhs, resolve, raw)
    return {
        "source": source,
        "target": target,
        "position_pairs": [{"source_bit": s, "target_bit": d}
                           for s, d in zip(source["bits_lsb_first"], target["bits_lsb_first"])],
        "nonblocking": nonblocking,
        "observation": "rhs_to_target_positions_at_assignment_evaluation",
        "guard_feasibility": "not_proven",
        "functional_influence": "not_proven",
    }


def audit_non_selection_copies(ast, index, graph):
    inventory, _ = audit_non_selection_inventory(ast, index, graph)
    resolver = SignalResolver(ast, index)
    raw = raw_layouts(index)
    items = []
    reasons, contexts = Counter(), Counter()
    coordinates = 0
    for row in inventory["items"]:
        if row["non_conversion_kind"] != "NamedValue":
            continue
        receipt = dict(row)
        items.append(receipt)
        owner = row["instance"]
        node = at(ast, row["ast_path"])
        try:
            candidate = expand(node, row["context"], lambda e: resolver.resolve_exact(owner, e), raw)
        except Unsupported as exc:
            receipt["reason"] = str(exc)
            reasons[str(exc)] += 1
            continue
        receipt["candidate"] = candidate
        contexts[row["context"]] += 1
        coordinates += len(candidate["position_pairs"])
        require(coordinates <= MAX_POSITION_PAIRS, "non-selection copy position budget")
    return {
        "schema_version": 1,
        "scope": "non_selection_direct_identically_typed_integral_copies",
        "items": items,
        "counts": {"named_sites": len(items), "admitted": sum(contexts.values()),
                   "refused": sum(reasons.values()), "position_pairs": coordinates,
                   "admitted_by_context": dict(contexts), "refusals_by_reason": dict(reasons)},
        "historical_graph_promoted": False,
        "design_coverage": "not_measured",
        "functional_influence": "not_proven",
    }, inventory
