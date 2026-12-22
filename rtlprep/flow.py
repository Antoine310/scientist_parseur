"""Parcours syntaxiques bornés des mises à jour always_ff depuis l'AST slang.

Ne simule ni les expressions, ni X/Z, ni les transitions temporelles.
L'analyse est *fail-closed* : un noeud inconnu ne devient jamais un
chemin sans écriture ou une priorité présumée.
"""
from __future__ import annotations

from typing import Any

from .index import build_index
from .symbols import SignalResolver

FLOW_SCHEMA_VERSION = 1
MAX_PROCESSES = 512
MAX_TARGETS = 2000
MAX_PATHS = 32
MAX_STATEMENTS = 512
MAX_DEPTH = 32
MAX_GUARDS = 16
MAX_WRITES_PER_PATH = 32
MAX_CONDITION_DEPTH = 10
MAX_CONDITION_NODES = 64
MAX_PROBE_NODES = 2048
ATOM_LIMIT = 96
LITERALS = frozenset({
    "IntegerLiteral", "RealLiteral", "StringLiteral",
    "UnbasedUnsizedIntegerLiteral", "Null",
})


class _Unknown(Exception):
    """Une structure non couverte interdit toute conclusion sur le maintien."""


def _source(node: Any) -> dict[str, Any] | None:
    if not isinstance(node, dict):
        return None
    file = node.get("source_file_start") or node.get("source_file")
    line = node.get("source_line_start") or node.get("source_line")
    if not isinstance(file, str) or not file:
        return None
    return {"file": file, "line": line if type(line) is int and line > 0 else None}


def _condition(node: Any, path: str, resolve, budget: list[int],
               depth: int = 0) -> dict[str, Any]:
    budget[0] += 1
    if budget[0] > MAX_CONDITION_NODES or depth > MAX_CONDITION_DEPTH:
        raise _Unknown("condition_too_large")
    if not isinstance(node, dict):
        raise _Unknown("condition_not_ast")
    kind = node.get("kind")
    if kind == "NamedValue":
        signal = resolve(path, node)
        if signal is not None:
            return {"kind": "signal", "path": signal}
        raise _Unknown("condition_unresolved_symbol")
    if kind in LITERALS:
        value = node.get("value")
        return {"kind": "literal", "value": str(value)[:ATOM_LIMIT]
                if value is not None else None}
    if kind == "UnaryOp":
        op = node.get("op")
        if not isinstance(op, str) or not op or len(op) > 64:
            raise _Unknown("invalid_unary_operator")
        return {"kind": "unary", "operator": op,
                "operand": _condition(node.get("operand"), path, resolve,
                                      budget, depth + 1)}
    if kind == "BinaryOp":
        op = node.get("op")
        if not isinstance(op, str) or not op or len(op) > 64:
            raise _Unknown("invalid_binary_operator")
        return {"kind": "binary", "operator": op,
                "left": _condition(node.get("left"), path, resolve,
                                    budget, depth + 1),
                "right": _condition(node.get("right"), path, resolve,
                                     budget, depth + 1)}
    if kind in ("Conversion", "SignedConversion"):
        return {"kind": "conversion", "ast_kind": kind,
                "operand": _condition(node.get("operand"), path, resolve,
                                      budget, depth + 1)}
    raise _Unknown("condition_unsupported_" + str(kind)[:64])


def _simple_rhs(node: Any, depth: int = 0) -> bool:
    """Écarter fonctions / assignations imbriquées et effets de bord possibles."""
    if depth > MAX_CONDITION_DEPTH or not isinstance(node, dict):
        return False
    kind = node.get("kind")
    if kind in LITERALS or kind == "NamedValue":
        return True
    if kind in ("UnaryOp", "Conversion", "SignedConversion"):
        return _simple_rhs(node.get("operand"), depth + 1)
    if kind == "BinaryOp":
        return (_simple_rhs(node.get("left"), depth + 1)
                and _simple_rhs(node.get("right"), depth + 1))
    return False


def _target_bases(node: Any, path: str, resolve, budget: list[int], depth=0):
    """Identify possible base targets, not a supported whole-register write."""
    budget[0] -= 1
    if budget[0] < 0 or depth > MAX_DEPTH:
        return set(), False, True
    if not isinstance(node, dict):
        return set(), False, False
    kind = node.get("kind")
    if kind == "NamedValue":
        target = resolve(path, node)
        return ({target}, True, False) if target is not None else (set(), False, False)
    if kind in ("ElementSelect", "RangeSelect", "MemberAccess"):
        return _target_bases(node.get("value"), path, resolve, budget, depth+1)
    if kind == "Concatenation":
        operands = node.get("operands")
        if not isinstance(operands, list) or not operands:
            return set(), False, False
        result = set(); complete = True
        for operand in operands:
            targets, resolved, bounded = _target_bases(operand,path,resolve,budget,depth+1)
            result.update(targets); complete &= resolved
            if bounded:
                return result, False, True
        return result, complete, False
    return set(), False, False


def _candidate_targets(body: Any, path: str, resolve):
    """Bounded syntax probe: retain identified bases and explicit unknowns."""
    targets = set(); pending = [body]; seen = 0
    counts = {"assignment_occurrences": 0, "nonwhole_target_assignments": 0,
              "unresolved_target_assignments": 0, "probe_truncated": False}
    budget = [MAX_PROBE_NODES]
    while pending:
        if seen >= MAX_PROBE_NODES:
            counts["probe_truncated"] = True
            break
        node = pending.pop(); seen += 1
        if isinstance(node,list):
            children = node
        elif isinstance(node,dict):
            if node.get("kind") == "Assignment":
                counts["assignment_occurrences"] += 1
                lhs = node.get("left")
                if not isinstance(lhs,dict) or lhs.get("kind") != "NamedValue":
                    counts["nonwhole_target_assignments"] += 1
                found, resolved, bounded = _target_bases(lhs,path,resolve,budget)
                targets.update(found)
                counts["unresolved_target_assignments"] += not resolved
                counts["probe_truncated"] |= bounded
            children = [v for k,v in node.items()
                        if k not in ("type","definition","internalSymbol") and isinstance(v,(dict,list))]
        else:
            continue
        remaining = max(0, MAX_PROBE_NODES-seen-len(pending))
        if len(children)>remaining:
            counts["probe_truncated"] = True
        pending.extend(reversed(children[:remaining]))
    return targets, counts


FLOW_LIMIT_FIELDS = ("processes_without_writes", "processes_without_resolved_target",
                     "unresolved_target_assignments", "nonwhole_target_assignments",
                     "probe_truncated_processes")


def inherited_flow_limits(counts):
    """Legacy snapshots did not publish these diagnostics; absence is not zero."""
    return {k: counts[k] for k in FLOW_LIMIT_FIELDS if k in counts}


def build_register_flow(ast: dict[str, Any], *, expected_top: str,
                        index: dict[str, Any] | None = None) -> dict[str, Any]:
    """Énumérer les chemins syntaxiques vers chaque registre always_ff.

    Les branches sont des alternatives syntaxiques, non des contraintes
    satisfiables. La dernière NBA sur un même chemin est notée sans
    déduire sa valeur finale ni sa portée inter-processus.
    """
    return _build_register_flow(ast, expected_top, index)


def _build_register_flow(ast, expected_top, index, qualify=None):
    """Use one traversal for v1 and the opt-in parameter view, without site joins."""
    structural = index if index is not None else build_index(ast, expected_top=expected_top)
    if structural.get("schema_version") != 1 or structural.get("top") != expected_top:
        raise ValueError("Index RTL v1/top incohérent pour register_flow")
    instances = {x["path"]: x for x in structural["instances"]}
    resolver = SignalResolver(ast, structural)
    legacy = resolver.addressless_legacy_ast
    resolve = resolver.resolve if legacy else resolver.resolve_exact
    process_inventory = []
    items: list[dict[str, Any]] = []
    stats: dict[str, Any] = {
        "always_ff_seen": 0, "complete_processes": 0,
        "partial_processes": 0, "truncated": False,
        **dict.fromkeys(FLOW_LIMIT_FIELDS, 0),
    }

    def analyze(path: str, block: dict[str, Any]) -> None:
        if stats["always_ff_seen"] >= MAX_PROCESSES or len(items) >= MAX_TARGETS:
            stats["truncated"] = True
            return
        stats["always_ff_seen"] += 1
        process = f"{path}#ff{stats['always_ff_seen']}"
        source = _source(block)
        body = block.get("body")
        targets, probe = _candidate_targets(body, path, resolve)
        record = {"process": process, "instance": path, "source": source,
                  "target_bases": sorted(targets), **probe}
        process_inventory.append(record)
        for key in ("nonwhole_target_assignments", "unresolved_target_assignments"):
            stats[key] += probe[key]
        if probe["probe_truncated"]:
            stats["truncated"] = True
            stats["probe_truncated_processes"] += 1
        if not targets and probe["assignment_occurrences"]:
            stats["processes_without_resolved_target"] += 1

        statements_seen = [0]
        order_by_ast_id: dict[int, int] = {}
        events: list[dict[str, Any]] = []
        event_seen = [False]
        State = tuple[tuple[dict[str, Any], ...], tuple[dict[str, Any], ...]]

        def walk(node: Any, states: list[State], depth: int = 0,
                 inside_timed: bool = False) -> list[State]:
            statements_seen[0] += 1
            if statements_seen[0] > MAX_STATEMENTS or depth > MAX_DEPTH:
                raise _Unknown("statement_limit")
            if len(states) > MAX_PATHS:
                raise _Unknown("path_limit")
            if node is None:
                return states
            if not isinstance(node, dict):
                raise _Unknown("statement_malformed")
            kind = node.get("kind")
            if kind in ("Empty", "EmptyStatement"):
                return states
            if kind in ("List", "StatementList", "Block"):
                key = {"List": "list", "StatementList": "statements", "Block": "body"}[kind]
                children = node.get(key)
                if isinstance(children, dict):
                    # slang may serialize a one-statement List/Block as an AST
                    # object instead of an array, including for real counters.
                    return walk(children, states, depth + 1, inside_timed)
                if not isinstance(children, list):
                    raise _Unknown("statement_list_malformed")
                for child in children:
                    states = walk(child, states, depth + 1, inside_timed)
                return states
            if kind == "Timed":
                if depth > 1 or inside_timed or event_seen[0]:
                    raise _Unknown("nested_or_ambiguous_timing")
                event_seen[0] = True
                timing = node.get("timing")
                if not isinstance(timing, dict):
                    raise _Unknown("unsupported_timing")
                # slang v12.1 serializes a single edge directly as SignalEvent.
                # Match the event handling already used by dependencies.py.
                if timing.get("kind") == "SignalEvent":
                    raw = [timing]
                elif timing.get("kind") == "EventList":
                    raw = timing.get("events")
                else:
                    raise _Unknown("unsupported_timing")
                if not isinstance(raw, list) or not 1 <= len(raw) <= 16:
                    raise _Unknown("invalid_event_list")
                for event in raw:
                    if not isinstance(event, dict) or event.get("kind") != "SignalEvent":
                        raise _Unknown("unsupported_event")
                    if qualify is not None and any(k not in {"kind", "edge", "expr"}
                                                   and not k.startswith("source_") for k in event):
                        raise _Unknown("qualified_event_modifier")
                    edge, signal = event.get("edge"), resolve(path, event.get("expr"))
                    if edge not in ("PosEdge", "NegEdge") or signal is None:
                        raise _Unknown("unsupported_event_expression")
                    events.append({"edge": edge, "signal": signal})
                stmt = node.get("stmt")
                if not isinstance(stmt, dict):
                    raise _Unknown("missing_timed_statement")
                return walk(stmt, states, depth + 1, True)
            if kind == "Conditional":
                conditions = node.get("conditions")
                if not (isinstance(conditions, list) and len(conditions) == 1
                        and isinstance(conditions[0], dict)):
                    raise _Unknown("unsupported_conditional")
                if not isinstance(node.get("ifTrue"), dict):
                    raise _Unknown("missing_if_true_branch")
                cond = _condition(conditions[0].get("expr"), path, resolve, [0])
                fork: list[State] = []
                for branch, field in (("then", "ifTrue"), ("else", "ifFalse")):
                    expanded: list[State] = []
                    for guards, writes in states:
                        if len(guards) >= MAX_GUARDS:
                            raise _Unknown("guards_limit")
                        expanded.append((
                            guards + ({"kind": "if", "branch": branch, "condition": cond},),
                            writes,
                        ))
                    fork.extend(walk(node.get(field), expanded, depth + 1,
                                     inside_timed))
                    if len(fork) > MAX_PATHS:
                        raise _Unknown("path_limit")
                return fork
            if kind == "ExpressionStatement":
                assignment = node.get("expr")
                if not isinstance(assignment, dict) or assignment.get("kind") != "Assignment":
                    raise _Unknown("unsupported_expression_statement")
                target = resolve(path, assignment.get("left"))
                if target is None or assignment.get("isNonBlocking") is not True:
                    raise _Unknown("unsupported_assignment_target_or_kind")
                if not _simple_rhs(assignment.get("right")):
                    raise _Unknown("rhs_may_have_unsupported_side_effect")
                marker = id(assignment)
                if marker not in order_by_ast_id:
                    order_by_ast_id[marker] = len(order_by_ast_id) + 1
                try:
                    rhs = _condition(assignment.get("right"), path, resolve, [0])
                except _Unknown as exc:
                    # The flow may remain syntactically understood, but its
                    # next-state RHS must never be reported as a known value.
                    rhs = {"kind": "unknown", "reason": str(exc)}
                if qualify is not None and not legacy:
                    rhs = qualify(path, assignment, resolve, rhs)
                write = {
                    "order": order_by_ast_id[marker],
                    "source": _source(assignment) or _source(node),
                    "rhs": rhs,
                }
                out: list[State] = []
                for guards, writes in states:
                    if len(writes) >= MAX_WRITES_PER_PATH:
                        raise _Unknown("writes_limit")
                    out.append((guards, writes + ({"target": target, **write},)))
                return out
            raise _Unknown("unsupported_statement_" + str(kind)[:64])

        if not isinstance(body, dict):
            failure = "missing_procedural_body"
            states = []
        else:
            try:
                states = walk(body, [((), ())])
                if not event_seen[0] or not events:
                    raise _Unknown("missing_event_list")
                failure = None
            except _Unknown as exc:
                states = []
                failure = str(exc)

        if probe["probe_truncated"]:
            failure = "target_probe_budget"
        elif failure is None and probe["unresolved_target_assignments"]:
            failure = "unresolved_assignment_target"
        elif failure is None and probe["nonwhole_target_assignments"]:
            failure = "nonwhole_assignment_target"
        if failure is not None:
            record.update(status="partial", reason=failure)
            stats["partial_processes"] += 1
            for name in sorted(targets):
                if len(items) >= MAX_TARGETS:
                    stats["truncated"] = True
                    return
                items.append({
                    "target": name, "process": process,
                    "coverage": "partial", "reason": failure,
                    "source": source, "events": events,
                    "hold_candidate": "unknown", "paths": [],
                })
            return

        if not targets:
            # A fully walked empty body is not proof of no writer elsewhere.
            record.update(status="no_explicit_writes_in_supported_process")
            stats["processes_without_writes"] += 1
            return
        record.update(status="complete")
        stats["complete_processes"] += 1
        for name in sorted(targets):
            if len(items) >= MAX_TARGETS:
                stats["truncated"] = True
                return
            target = name
            paths: list[dict[str, Any]] = []
            for guards, writes in states:
                active = [
                    {"order": w["order"], "source": w["source"], "rhs": w["rhs"]}
                    for w in writes if w["target"] == target
                ]
                paths.append({
                    "guards": list(guards),
                    "write_count": len(active),
                    "writes_in_execution_order": active,
                    "last_nonblocking_write": active[-1] if active else None,
                })
            items.append({
                "target": target,
                "process": process,
                "coverage": "syntactic_paths_supported",
                "source": source,
                "events": events,
                "path_count": len(paths),
                "hold_candidate": ("syntactic_unwritten_path"
                                   if any(p["write_count"] == 0 for p in paths)
                                   else "no_unwritten_path_in_enumerated_paths"),
                "same_path_multiple_nba": any(p["write_count"] > 1 for p in paths),
                "paths": paths,
            })

    def visit(members: Any, parent: str | None = None) -> None:
        if not isinstance(members, list):
            return
        for node in members:
            if not isinstance(node, dict) or node.get("isUninstantiated") is True:
                continue
            kind = node.get("kind")
            if kind in ("GenerateBlock", "GenerateBlockArray", "Scope"):
                if node.get("isUninstantiated") is not True:
                    visit(node.get("members"), parent)
            elif kind == "Instance":
                name = node.get("name")
                if not isinstance(name, str):
                    raise ValueError("Instance non nommée dans register_flow")
                path = resolver.instance_path(node,parent)
                if path not in instances:
                    raise ValueError("Instance non indexée dans register_flow")
                body = node.get("body")
                if not isinstance(body, dict):
                    raise ValueError("Instance sans corps dans register_flow")
                visit(body.get("members"), path)
            elif kind == "ProceduralBlock" and parent is not None:
                if node.get("procedureKind") == "AlwaysFF":
                    analyze(parent, node)

    visit(ast.get("design", {}).get("members"))
    items.sort(key=lambda item: (item["target"], item["process"]))
    return {
        "schema_version": FLOW_SCHEMA_VERSION,
        "scope": "always_ff_syntactic_paths_only",
        "items": items,
        "identity_policy": "legacy_addressless_unique_name" if legacy else "exact_semantic_address",
        "process_inventory": process_inventory,
        "counts": {"captured": len(items), **stats},
        "caveat": (
            "Chemins de contrôle syntaxiques, sans test de faisabilité des gardes. "
            "Un chemin sans écriture est un candidat de maintien local au processus, "
            "pas une preuve de maintien du signal. La dernière NBA est un ordre "
            "local au même chemin, sans simulation, X/Z ni analyse inter-processus. "
            "Les procédures partielles ne permettent aucune conclusion. "
            "Les bases de cibles partielles ne sont pas des écritures entières. "
            "Les processus sans cible résolue et les budgets restent visibles ; "
            "une liste vide ne prouve pas l'absence d'écriture."
        ),
    }
