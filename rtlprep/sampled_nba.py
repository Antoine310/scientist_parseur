"""Evaluate bounded scalar paths from one local process at isolated events."""
import re

from .bit_widths import integral_shape, width
from .sequential import build_sequential_candidates
from .typed_layout import raw_layouts

BIT = re.compile(r"1'[bB]([01])")


def read_bit(values, name):
    if name not in values or type(values[name]) is not int or values[name] not in (0, 1):
        raise ValueError(f"unavailable_binary_sample: {name}")
    return values[name]


def evaluate(node, values, scalar, depth=0):
    if not isinstance(node, dict) or depth > 8:
        raise ValueError("unqualified_scalar_path_expression")
    kind = node.get("kind")
    if kind == "signal" and node.get("path") in scalar:
        return read_bit(values, node["path"])
    if kind == "unary" and node.get("operator") == "LogicalNot":
        return 1 - evaluate(node["operand"], values, scalar, depth + 1)
    if kind == "conversion" and node.get("operand", {}).get("kind") == "literal":
        return evaluate(node["operand"], values, scalar, depth + 1)
    if kind == "literal" and isinstance(node.get("value"), str) and (token := BIT.fullmatch(node["value"])):
        return int(token[1])
    raise ValueError("unqualified_scalar_path_expression")


def active(guards, values, scalar):
    for guard in guards:
        if guard.get("kind") != "if" or guard.get("branch") not in ("then", "else"):
            raise ValueError("unqualified_scalar_path_guard")
        enabled = evaluate(guard["condition"], values, scalar)
        if enabled != int(guard["branch"] == "then"):
            return False
    return True


def reconcile(flow, index, target, samples):
    layouts = raw_layouts(index)
    scalar = {name for name, spelling in layouts.items()
              if (shape := integral_shape(spelling)) is not None and width(shape) == 1}
    candidates = build_sequential_candidates(flow)
    selected = [r for r in candidates["items"] if r["target"] == target]
    if (target not in scalar or len(selected) != 1 or candidates["counts"]["truncated"]
            or selected[0]["coverage"] != "syntactic_candidates_supported"
            or selected[0]["multiple_processes_same_target"]):
        raise ValueError("unqualified_local_register_path")
    row = selected[0]
    events = row["events"]
    if (not 1 <= len(events) <= 2 or len({e["signal"] for e in events}) != len(events)
            or any(e["signal"] not in scalar or e["edge"] not in ("PosEdge", "NegEdge") for e in events)):
        raise ValueError("unqualified_register_events")

    records = []
    for sample in samples:
        before, after = sample["before"], sample["after"]
        event_values = [(e, read_bit(before, e["signal"]), read_bit(after, e["signal"])) for e in events]
        changes = [e for e, a, b in event_values if a != b]
        old, observed = read_bit(before, target), read_bit(after, target)
        if len(changes) > 1:
            records.append({"id": sample["id"], "status": "outside_contract", "reason": "coincident_event_changes"})
            continue
        fired = [e for e, a, b in event_values if (a, b) == ((0, 1) if e["edge"] == "PosEdge" else (1, 0))]
        entry = {"id": sample["id"], "status": "matched_value", "target": target,
                 "event": fired[0] if fired else None, "path_index": None,
                 "modeled_last_write": None, "local_overwritten_orders": []}
        predicted = old
        if fired:
            sampled = {**before, **{e["signal"]: b for e, _, b in event_values}}
            other_reads = before.keys() - {e["signal"] for e in events} - {target}
            if any(k not in after or before[k] != after[k] for k in other_reads):
                records.append({"id": sample["id"], "status": "outside_contract", "reason": "racing_sampled_inputs"})
                continue
            paths = [p for p in row["paths"] if active(p["guards"], sampled, scalar)]
            if len(paths) != 1:
                raise ValueError("unique_active_path_not_established")
            path = paths[0]
            entry.update(path_index=path["path_index"], local_overwritten_orders=path["local_overwritten_orders"])
            write = path["transition_candidate"]
            if write["kind"] == "last_nba_rhs_syntax":
                predicted = evaluate(write["rhs"], sampled, scalar)
                entry["modeled_last_write"] = {"order": write["write_order"], "source": write["source"]}
            elif write["kind"] != "unwritten_in_this_process":
                raise ValueError("unqualified_last_nba")
        if predicted != observed:
            raise ValueError(f"observed_register_value_differs: {sample['id']}")
        records.append({**entry, "pre_q": old, "post_q": observed})
    return {"scope": "scalar_binary_local_process_at_isolated_events", "process": row["process"],
            "items": records, "observation_phase": "settled_pre_event_and_after_nba",
            "writer_execution_observed": False}
