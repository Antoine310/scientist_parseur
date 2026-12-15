"""One isolated positive edge through scalar copies, guards and ordered NBAs."""
from .completeness_reference import digest
from .dynamic_conversion_candidates import require
from .sampled_nba import read_bit
from .scalar_cones import evaluate
from .sequential import build_sequential_candidates


def compile_transfer(model, flow):
    """Project each syntactic guard onto a pre-edge leaf, preserving source order."""
    require(digest(flow) == model["register_flow_sha256"], "mismatched_register_flow")
    candidates = build_sequential_candidates(flow)
    counts = candidates["counts"]
    require(len(model["registers"]) == len(candidates["items"]) == len(flow["items"]) == 1
            and not any(counts[k] for k in ("truncated", "cross_process_targets", "unresolved_target_assignments",
                                            "nonwhole_target_assignments", "probe_truncated_processes")),
            "unresolved_writer_population")
    row = candidates["items"][0]
    target = model["registers"][0]
    require(row["coverage"] == "syntactic_candidates_supported" and row["target"] == target
            and not row["multiple_processes_same_target"], "unqualified_writer")
    events = row["events"]
    require(len(events) == 1 and events[0]["edge"] == "PosEdge", "need_single_posedge")
    cones = model["cones"]
    clock = cones[events[0]["signal"]]
    require(not clock["inverted"] and clock["source"] in model["inputs"], "unresolved_clock")

    def signal(expr):
        pin = expr.get("path")
        require(expr.get("kind") == "signal" and pin in cones
                and cones[pin]["source"] != clock["source"], "unsupported_or_clock_dependent_expression")
        return pin

    paths = []
    for path, raw in zip(row["paths"], flow["items"][0]["paths"], strict=True):
        predicates = []
        for guard in path["guards"]:
            require(guard.get("kind") == "if" and guard.get("branch") in ("then", "else"),
                    "unsupported_guard")
            pin = signal(guard["condition"])
            origin = cones[pin]
            predicates.append({"pin": pin, "leaf": origin["source"],
                               "equals": int((guard["branch"] == "then") ^ origin["inverted"])})
        writes = [{"order": w["order"], "source": w["source"], "pin": signal(w["rhs"])}
                  for w in raw["writes_in_execution_order"]]
        orders = [w["order"] for w in writes]
        require(len(writes) == path["write_count"] and orders == sorted(set(orders))
                and orders[:-1] == path["local_overwritten_orders"], "inconsistent_writer_order")
        selected = path["transition_candidate"]
        if writes:
            require(selected["kind"] == "last_nba_rhs_syntax" and selected["write_order"] == orders[-1]
                    and signal(selected["rhs"]) == writes[-1]["pin"], "inconsistent_winner")
        else:
            require(selected["kind"] == "unwritten_in_this_process", "unresolved_hold")
        paths.append({"path_index": path["path_index"], "predicates": predicates, "writes": writes})
    return {"target": target, "clock": clock["source"], "paths": paths, "model": model,
            "scope": "single_scalar_process_isolated_posedge"}


def step(transfer, controls, state):
    model, target = transfer["model"], transfer["target"]
    require(set(controls) == set(model["inputs"]) - {transfer["clock"]}, "missing_or_extra_controls")
    values = {**controls, target: state}
    for key in values:
        read_bit(values, key)
    matches = [p for p in transfer["paths"] if all(values[g["leaf"]] == g["equals"] for g in p["predicates"])]
    require(len(matches) == 1, "guard_partition_not_unique")
    path = matches[0]
    writes = path["writes"]
    # All evaluations use the same pre-edge state, including overwritten writes.
    scheduled = [evaluate(model["cones"][w["pin"]], values) for w in writes]
    return {"pre": state, "post": scheduled[-1] if scheduled else state, "path_index": path["path_index"],
            "scheduled": scheduled, "orders": [w["order"] for w in writes]}


def unroll(transfer, controls_by_edge, initial_state, output):
    """Propagate a single state bit across an ordered sequence of isolated edges."""
    require(1 <= len(controls_by_edge) <= 256, "edge_budget")
    model = transfer["model"]
    cone = model["cones"].get(output)
    require(cone is not None and cone["source"] == transfer["target"], "not_a_state_projection")
    records, state = [], initial_state
    for ordinal, controls in enumerate(controls_by_edge, start=1):
        transition = step(transfer, controls, state)
        state = transition["post"]
        records.append({**transition, "edge": ordinal,
                        "output": evaluate(cone, {transfer["target"]: state})})
    return records
