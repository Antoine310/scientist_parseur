"""Correlate resolved register events with settled local writer models."""

from .writer_nba_correspondence import correlate


def reconcile(model, register, samples):
    """Apply the isolated, active-low asynchronous register contract."""
    row, = register["items"]
    events = {item["edge"]: item["signal"] for item in row["events"]}
    if (row["status"] != "modeled" or row["sampling"] != "rhs_before_nba_update"
            or row["sampled_source"] != model["target"] or row["target"] != model["case_selector"]
            or events.keys() != {"PosEdge", "NegEdge"} or len(set(events.values())) != 2):
        raise ValueError("unrelated_writer_and_register_event_contract")
    width = row["width"]
    reset_value = row["reset_value"]["value"]
    result = []
    for sample in samples:
        before, after = sample["before"], sample["after"]
        clk, next_clk, rst, next_rst = before["clk"], after["clk"], before["reset_n"], after["reset_n"]
        if any(type(x) is not int or x not in (0, 1) for x in (clk, next_clk, rst, next_rst)):
            raise ValueError("not_binary_clock_or_reset")
        if any(type(x) is not int or not 0 <= x < (1 << width)
               for phase in (before, after) for x in (phase["d"], phase["q"])):
            raise ValueError("not_binary_register_values_within_width")
        base = {"sample": sample["sample"], "probe": sample["probe"]}
        if clk != next_clk and rst != next_rst:
            result.append({**base, "status": "outside_contract", "reason": "clock_reset_coincidence"})
            continue
        rising = clk == 0 and next_clk == 1
        reset_assertion = rst == 1 and next_rst == 0
        if rst == 0 and before["q"] != reset_value:
            raise ValueError("state_inconsistent_with_settled_active_reset")
        if reset_assertion or (rising and next_rst == 0):
            event, expected = "reset", reset_value
        elif rising:
            event, expected = "sample", before["d"]
        else:
            event, expected = "hold", before["q"]
        if expected != after["q"]:
            raise ValueError("register_event_observation_disagrees")
        entry = {**base, "status": "matched_value", "event": event, "post_q": after["q"]}
        if event == "sample":
            receipt = correlate(model, register, [{
                **base, "reset_n": next_rst, "pre_q": before["q"], "pre_d": before["d"],
                "post_q": after["q"], "readings": sample["readings"],
            }])["items"][0]
            entry["writer_model"] = receipt
        if event == "reset":
            entry["reset_assignment_ast_path"] = row["reset_assignment_ast_path"]
        result.append(entry)
    return {"scope": "exact_writer_model_at_isolated_register_event", "items": result,
            "clk_signal": events["PosEdge"], "reset_signal": events["NegEdge"],
            "phase": "settled_before_event_and_after_nba", "writer_sequence_observed": False,
            "cpu_reachability": "not_proven", "new_historical_edges": 0}
