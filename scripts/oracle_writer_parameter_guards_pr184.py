"""Frozen source census for instance parameter guards of controller writers."""
from scripts.oracle_non_selection_literal_mux_pr168 import fingerprint

GROUPS = {
    717: ("COREV_PULP", (729, 760, 769, 783, 787, 791, 799, 805, 807, 818, 829, 831,
                         838, 840, 867, 872, 877, 882, 887)),
    952: ("COREV_CLUSTER", (958,)),
    992: ("COREV_CLUSTER", (1004, 1008)),
}
DECLARATION_LINES = {
    "COREV_PULP": (1116, 513, 34),
    "COREV_CLUSTER": (1115, 514, 35),
}
# (case state, final next state) with instr_valid and id_ready high.
# Request debug at state 15 only. Other stimuli are zero.
PROBES = {
    (0, 0): ((15, 15), (6, 6), (7, 7)),
    (0, 1): ((15, 13), (6, 6), (7, 7)),
    (1, 0): ((15, 15), (6, 5), (7, 6)),
    (1, 1): ((15, 13), (6, 5), (7, 6)),
}


def expected_blockers(early_line, later_line):
    return [[side, site, line, param] for side, site in (("early", early_line), ("later", later_line))
            for line, (param, writers) in GROUPS.items() if site in writers]


def verify(design, ast, contexts, previous, report):
    from scripts.oracle_non_selection_literal_mux_pr168 import dereference
    from scripts.oracle_writer_case_guards_pr182 import TARGET

    writer_lines = {r["ast_path"]: r["source"]["line"]
                    for group in contexts["targets"] for r in group["observed_direct_sites"]}
    outstanding = {(r["target"], r["early_ast_path"], r["later_ast_path"]): (r["prior_refusal"], r["reason"])
                   for r in previous["items"] if "reason" in r}
    known, seen, sites = [], {}, set()
    for row in report["items"]:
        target, early, later = (row[k] for k in ("target", "early_ast_path", "later_ast_path"))
        assert outstanding.pop((target, early, later)) == (row["prior_refusal"], row["nested_if_refusal"])
        a, b = writer_lines[early], writer_lines[later]
        required = expected_blockers(a, b)
        actual = []
        assert not row["guard_refusals"]
        for blocker in row["blockers"]:
            side = blocker["writer"]
            site = a if side == "early" else b
            ptr = blocker["condition_ast_path"]
            predicate = dereference(ast, ptr)
            line = predicate["source_line_start"]
            name, _ = GROUPS[line]
            guard = report["guards"][ptr]
            assert target == TARGET and blocker["branch"] == "ifTrue"
            writer = early if side == "early" else later
            assert writer.startswith(ptr.removesuffix("/conditions/0/expr") + "/ifTrue/")
            assert guard["guard_value"] == guard["parameter_value"] == 0
            expr = predicate if line == 717 else predicate["left"]["operand"]
            assert guard["comparison_literal"] == (None if line == 717 else 1)
            assert guard["comparison_operator"] == (None if line == 717 else "Equality")
            assert expr["symbol"].split(" ", 1)[1] == name
            assert tuple(b["instance"] for b in guard["bindings"]) == (
                "cv32e40p_core.id_stage_i.controller_i", "cv32e40p_core.id_stage_i", "cv32e40p_core")
            for binding, source_line in zip(guard["bindings"], DECLARATION_LINES[name], strict=True):
                decl, init = [dereference(ast, binding[k]) for k in ("declaration_ast_path", "initializer_ast_path")]
                assert init is decl["initializer"] and decl["name"] == binding["parameter"] == name
                assert decl["isPort"] is True and decl["isBody"] is False and decl["isLocal"] is False
                assert str(decl["addr"]) + " " + name == expr["symbol"]
                assert decl["value"] == "0" and init["source_line_start"] == source_line
                method = "immediate_parent_reference" if init["kind"] == "NamedValue" else "typed_literal_initializer"
                assert binding["method"] == method
                expr = init
            assert expr["operand"]["value"] == "0"
            actual.append([side, site, line, name])
            seen[ptr] = line
            sites.add(site)
        assert sorted(actual) == sorted(required)
        if required:
            assert row["status"] == "excluded_for_exact_elaboration"
            known.append([a, b, actual])
        else:
            assert row["status"] == "unresolved"
    assert not outstanding and set(report["guards"]) == set(seen)
    assert report["new_historical_edges"] == 0 and not report["historical_graph_promoted"]
    assert all(report[k] == "not_proven" for k in ("cpu_reachability", "priority", "timing"))
    result = (len(known), len(report["items"]) - len(known), sum(len(x[2]) for x in known), len(sites))
    if design == "core":
        assert set(seen.values()) == set(GROUPS) and result == (86, 101, 150, 22)
        assert fingerprint(known) == "7e47286b6a146df5ef548d4c6e0299bb3a03f7c3b1d1487a87d7a8ddfbfcf55b"
        assert report["counts"] == {"excluded_for_exact_elaboration": 86, "unresolved": 101}
    else:
        assert design == "alu" and result == (0, 0, 0, 0) and report["counts"] == {}
    return {"excluded": result[0], "unresolved": result[1], "blocker_receipts": result[2],
            "writer_sites": result[3], "verdict_sha256": fingerprint(known)}
