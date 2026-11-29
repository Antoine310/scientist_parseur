"""PR128: short-lived preparation shared by compatible, read-only audits.

No cross-call cache and no serialized AST object identities. Old independent
entry paths in PR123/125 remain available for differential comparison.
"""
import json
from collections import defaultdict
from .array_dependencies import layouts
from .bitaccess import build_bit_access_index
from .capture_audit import audit_capture
from .residual_audit import exact_links, reconcile_capture
from .symbols import SignalResolver
from .typed_layout import raw_layouts
from .parameter_mux_candidates import inventory


class _Preparation:
    def __init__(self, ast, index, graph):
        self.inputs = (ast, index, graph)
        self.census = audit_capture(ast, index, graph)
        _, _, self.residual, _, _, _ = exact_links(graph)
        captured = []
        self.replay = build_bit_access_index(
            ast, expected_top=index["top"], index=index, captured_assignments=captured)
        if json.loads(json.dumps(self.replay)) != graph["bit_accesses"]:
            raise ValueError("bit_access_replay_disagreement")
        self.cap = reconcile_capture(self.replay, captured)
        self.resolver = SignalResolver(ast, index)
        self.raw, self.declared = raw_layouts(index), layouts(index)
        self.inv = inventory(ast)
        self.flat = graph["bit_dependency_graph"]
        if len(self.flat["edges"]) > 100000:
            raise ValueError("historical_edge_budget")
        self.edges = defaultdict(list)
        for e in self.flat["edges"]:
            i = e.get("assignment_id")
            if type(i) is not int or not 0 <= i < len(self.flat["items"]):
                raise ValueError("invalid_historical_edge_identity")
            self.edges[i].append(e)

    def require_inputs(self, ast, index, graph):
        if not all(a is b for a, b in zip(self.inputs, (ast, index, graph))):
            raise ValueError("shared_preparation_input_identity_disagreement")

    def common(self, ast, index, graph):
        self.require_inputs(ast, index, graph)
        return (self.census, self.residual, self.replay, self.cap, self.resolver,
                self.raw, self.declared, self.inv, self.flat, self.edges)


def audit_compatible(ast, index, graph):
    """Fresh, single-call preparation; return independently identifiable reports."""
    from .localparam_range_concat_candidates import audit_localparam_range_concat
    from .arithmetic_range_candidates import audit_arithmetic_range
    from .scalar_control_candidates import audit_scalar_control
    p = _Preparation(ast, index, graph)
    return {
        "pr123": audit_localparam_range_concat(ast, index, graph, _prepared=p),
        "pr125": audit_arithmetic_range(ast, index, graph, _prepared=p),
        "pr128": audit_scalar_control(ast, index, graph, _prepared=p),
    }
