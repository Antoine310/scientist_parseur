"""Join a settled direct-writer model to an observed local NBA sample."""


def correlate(model, register, samples):
    row, = register["items"]
    if (row["status"] != "modeled" or row["sampled_source"] != model["target"]
            or row["target"] != model["case_selector"] or row["sampling"] != "rhs_before_nba_update"):
        raise ValueError("unrelated_writer_and_register_endpoints")
    scenarios = {r["probe"]: r for r in model["items"]}
    if len(scenarios) != len(model["items"]):
        raise ValueError("duplicate_writer_model_probes")
    results = []
    for sample in samples:
        expected = scenarios[sample["probe"]]
        result = {"sample": sample["sample"], "probe": sample["probe"]}
        if expected["status"] != "modeled":
            result.update(status="outside_contract", reason="writer_model_unavailable")
        elif sample["reset_n"] != 1 or sample["pre_q"] != model["selector_value"]:
            result.update(status="outside_contract", reason="reset_or_selector_outside_sample_domain")
        elif sample["readings"].keys() != expected["values"].keys():
            result.update(status="outside_contract", reason="incomplete_exact_read_bindings")
        elif sample["readings"] != expected["values"]:
            changed = sorted(k for k, v in sample["readings"].items() if v != expected["values"][k])
            result.update(status="outside_contract", reason="read_value_disagreement", different_signals=changed)
        else:
            writer = expected["trace"][-1]
            if not (sample["pre_d"] == writer["enum_value"] == sample["post_q"]):
                raise ValueError("observed_register_value_differs_from_model")
            result.update(status="matched", modeled_final_writer_ast_path=writer["ast_path"],
                          sample_nba_ast_path=row["sample_assignment_ast_path"], pre_d=sample["pre_d"],
                          post_q=sample["post_q"], matched_readings=len(sample["readings"]))
        results.append(result)
    return {"scope": "exact_direct_writer_to_local_nba_observation", "items": results,
            "trace_observed": False, "cpu_reachability": "not_proven", "new_historical_edges": 0}
