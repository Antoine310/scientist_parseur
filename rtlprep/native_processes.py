"""Static containment and explicit event controls in the elaborated tree."""
from collections import defaultdict

from .native_branches import region
from .native_spans import project, require

FAMILIES = ("process", "signal_event", "implicit_event")
KEYWORDS = {"Always": "always", "AlwaysComb": "always_comb", "AlwaysFF": "always_ff",
            "AlwaysLatch": "always_latch", "Initial": "initial", "Final": "final"}


def describe(family, node, syntax, locate):
    if family == "process":
        kind = node.procedureKind.name
        require(hasattr(syntax, "keyword") and kind in KEYWORDS, "other_process_syntax")
        require(syntax.keyword.rawText == KEYWORDS[kind], "procedure_keyword")
        return dict(procedure=kind, body=region(syntax.statement, node.body, locate))
    require(family == "signal_event", "implicit_sensitivity")
    event = syntax.expr if syntax.kind.name == "EventControlWithExpression" else syntax
    while event.kind.name == "ParenthesizedEventExpression":
        event = event.expr
    require(event.kind.name == "SignalEventExpression", "event_shape")
    require(event.iffClause is None and node.iffCondition is None, "iff")
    edge = node.edge.name
    require({"PosEdge": "posedge", "NegEdge": "negedge", "BothEdges": "edge",
             "None_": ""}.get(edge) == event.edge.rawText, "event_edge")
    return dict(edge=edge, expression=region(event.expr, node.expr, locate))


def processes(design, root, reference):
    owners, relations = {}, defaultdict(list)
    budget = 2000000

    def observe(path, slot, family, node):
        if family == "process":
            def mark(child):
                nonlocal budget
                budget -= 1
                if budget < 0:
                    raise ValueError("process visit budget")
                if child.kind.name in ("SignalEvent", "ImplicitEvent", "Assignment"):
                    if owners.setdefault((path, child), slot) != slot:
                        raise ValueError("multiple process owners")

            node.body.visit(mark)
        elif family in ("signal_event", "implicit_event", "assignment"):
            relations[path].append([slot, owners.pop((path, node), None)])

    result = project(design, root, reference, FAMILIES, describe, "native_process_spans_v1", observe=observe)
    if owners:
        raise ValueError("unvisited process children")
    result["relations"] = dict(relations)
    return result
