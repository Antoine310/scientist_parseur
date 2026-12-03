"""Independent source oracle for bounded sequences of scalar control reads."""
from scripts.oracle_non_selection_literal_mux_pr168 import fingerprint

# Late write, enum code, and (source line, name, taken Boolean arm) in order.
SITES = {
    381: (2, ((379, "wake_from_sleep_o", 1), (380, "debug_req_pending", 1))),
    384: (2, ((379, "wake_from_sleep_o", 1), (380, "debug_req_pending", 0))),
    460: (5, ((432, "branch_taken_ex_i", 0), (447, "data_err_i", 1))),
    478: (5, ((432, "branch_taken_ex_i", 0), (447, "data_err_i", 0), (464, "is_fetch_failed_i", 1))),
    925: (8, ((910, "data_err_i", 0), (923, "ex_valid_i", 1))),
}

# selector, irq wakeup, debug request, branch taken, data error,
# fetch failed, EX valid, observed wakeup, debug pending, data ack,
# CSR save IF, observed next state.
PROBES = (
    (2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2),
    (2, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 4),
    (2, 0, 1, 0, 0, 0, 0, 1, 1, 0, 0, 12),
    (5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 5),
    (5, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 5),
    (5, 0, 0, 0, 1, 1, 0, 0, 0, 1, 0, 9),
    (5, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 9),
    (8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 8),
    (8, 0, 0, 0, 1, 0, 1, 0, 0, 1, 0, 9),
    (8, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 9),
)


def verdict_fingerprint():
    return fingerprint([[285, n, code, [list(g) for g in guards]] for n, (code, guards) in SITES.items()])


def verify(design, ast, contexts, previous, report):
    from scripts.oracle_non_selection_literal_mux_pr168 import dereference
    from scripts.oracle_writer_case_guards_pr182 import ENUM_NAMES, TARGET

    paths = {r["ast_path"]: r["source"]["line"]
             for g in contexts["targets"] for r in g["observed_direct_sites"]}
    remaining = {(r["target"], r["early_ast_path"], r["later_ast_path"]): r
                 for r in previous["items"] if r["status"] == "unresolved"}
    result, total_masks, refusals = [], 0, {}
    for item in report["items"]:
        target, early, later = (item[k] for k in ("target", "early_ast_path", "later_ast_path"))
        prior = remaining.pop((target, early, later))
        for key in ("prior_refusal", "nested_if_refusal", "guard_refusals"):
            assert item[key] == prior[key]
        a, b = paths[early], paths[later]
        if a != 285 or b not in SITES:
            reason = ("writer_if_chain_requires_runtime_scalar" if a == 285 and b in (1247, 1251)
                      else "writer_if_chain_requires_short_direct_scalar_path")
            assert item["reason"] == reason and "candidate" not in item
            refusals[reason] = refusals.get(reason, 0) + 1
            continue
        model, (code, guards) = item["candidate"], SITES[b]
        assert target == TARGET and "reason" not in item
        assert model["selector_values"] == [code] and model["case_selector_width"] == 5
        case = model["case_ast_path"]
        assert dereference(ast, case)["source_line_start"] == 330
        assert model["case_selector_ast_path"] == case + "/expr"
        assert model["case_selector"] == TARGET.replace("ctrl_fsm_ns", "ctrl_fsm_cs")
        label, = model["case_label_ast_paths"]
        assert dereference(ast, label)["symbol"].split(" ", 1)[1] == ENUM_NAMES[code]
        checked = []
        for term, (line, name, taken) in zip(model["ordered_reads"], guards, strict=True):
            point = term["condition_ast_path"]
            expr = dereference(ast, point)
            assert expr["kind"] == "NamedValue" and expr["source_line_start"] == line
            assert expr["symbol"].split(" ", 1)[1] == name
            assert term["signal"] == TARGET.rsplit(".", 1)[0] + "." + name
            assert term["required_value"] == taken and term["bits_lsb_first"] == [0]
            assert later.startswith(point.removesuffix("/conditions/0/expr") + ("/ifTrue" if taken else "/ifFalse"))
            checked.append([line, name, taken])
        expected = [g[2] for g in guards]
        table = model["valuations_at_control_sites"]
        observed = {tuple(r["values_at_reads"]): r["path_admitted"] for r in table}
        assert len(observed) == len(table) == 1 << len(guards)
        assert all(len(key) == len(guards) and set(key) <= {0, 1} for key in observed)
        assert [list(k) for k, v in observed.items() if v] == [expected]
        assert all(v is (list(k) == expected) for k, v in observed.items())
        total_masks += len(table)
        result.append([a, b, code, checked])
    assert not remaining and report["refusals_by_reason"] == refusals
    assert (report["qualified"], report["unresolved"]) == (len(result), sum(refusals.values()))
    actual = (len(result), sum(refusals.values()), total_masks, fingerprint(result))
    if design == "core":
        assert actual == (5, 96, 24, "56a88e839d5172977e8240fdd0a8cde1884bffb6605a8976dee483bb0f36993f")
    else:
        assert design == "alu" and actual == (0, 0, 0, fingerprint([]))
    assert report["new_historical_edges"] == 0 and not report["historical_graph_promoted"]
    assert all(report[k] == "not_proven" for k in ("cpu_reachability", "priority", "timing"))
    return {"qualified": actual[0], "unresolved": actual[1], "inner_valuations": actual[2],
            "verdict_sha256": actual[3]}
