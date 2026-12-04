"""Source-first oracle for FLUSH_WB sequences and forced-bench observations."""
from collections import Counter

from scripts.oracle_non_selection_literal_mux_pr168 import dereference, fingerprint

LABELS = ("ebrk_insn_i", "ecall_insn_i", "mret_insn_i", "uret_insn_i",
          "dret_insn_i", "csr_status_i", "wfi_i", "fencei_insn_i")
STIMULI = ("data_err_q", "is_fetch_failed_i", "illegal_insn_q",
           "debug_req_pending", "debug_single_step_i", "debug_mode_q")
LINES = (285, 1022, 1052, 1063, 1073, 1078, 1082, 1086, 1099, 1102)


def expected_sequence(pattern, mask):
    data, fetch, illegal, pending, step, mode = ((mask >> i) & 1 for i in range(len(STIMULI)))
    prefix = ((285, 9), (1022, 5))
    if data or fetch:
        return prefix
    step_to_debug = step and not mode
    if illegal:
        return prefix + (((1052, 12),) if step_to_debug else ())
    # The unique case is evaluated only along this path.
    if pattern.bit_count() > 1:
        return None
    last = {1: (1063, 12) if step_to_debug else None, 2: (1073, 12) if step_to_debug else None,
            4: (1078, 10), 8: (1082, 10), 16: (1086, 10), 64: (1099, 12) if pending else (1102, 3)}
    return prefix + ((last[pattern],) if last.get(pattern) is not None else ())


def expected_matrix():
    for pattern in range(256):
        for mask in range(64):
            yield pattern, mask, expected_sequence(pattern, mask)


def statistics(matrix):
    counts = Counter(seq for _, _, seq in matrix)
    refused = counts.pop(None, 0)
    modeled = sum(counts.values())
    return {
        "modeled": modeled, "refused": refused,
        "steps": sum(len(trace) * count for trace, count in counts.items()),
        "last_writers": sorted({trace[-1][0] for trace in counts}),
        "traces": [{"steps": [list(x) for x in t], "valuations": n} for t, n in sorted(counts.items())],
        "matrix_sha256": fingerprint(matrix),
    }


def verify(ast, context, model):
    assert model["selector_value"] == 9 and model["direct_writer_count"] == 10
    assert model["new_historical_edges"] == 0 and not model["historical_graph_promoted"]
    lines_by_path = {r["ast_path"]: r["source"]["line"]
                     for g in context["targets"] for r in g["observed_direct_sites"]}
    bound = {path: lines_by_path[path] for path in model["rhs_models"]}
    assert sorted(bound.values()) == list(LINES)
    for path, line in bound.items():
        node = dereference(ast, path)
        assert node["source_line_start"] == line and node["isNonBlocking"] is False
    tested = []
    for n, (row, (pattern, mask, expected)) in enumerate(zip(model["items"], expected_matrix(), strict=True)):
        assert row["probe"] == str(n)
        if expected is None:
            assert row["status"] == "outside_contract" and row["reason"] == "local_last_multiple_true_case_labels"
            tested.append((pattern, mask, None))
        else:
            assert row["status"] == "modeled"
            reads = {name.rsplit(".", 1)[-1]: v for name, v in row["values"].items()}
            assert reads == ({n: pattern >> i & 1 for i, n in enumerate(LABELS)}
                             | {n: mask >> i & 1 for i, n in enumerate(STIMULI)})
            trace = tuple((bound[w["ast_path"]], w["enum_value"]) for w in row["trace"])
            assert trace == expected
            tested.append((pattern, mask, trace))
    stats = statistics(tested)
    assert stats["modeled"] == 14408 and stats["refused"] == 1976 and stats["last_writers"] == list(LINES[1:])
    return stats


def verify_observations(rows):
    seen = set()
    for pattern, mask, selector, *observations in rows:
        assert pattern in (0, 1, 2, 4, 8, 16, 32, 64, 128) and 0 <= mask < 64 and selector == 9
        assert (pattern, mask) not in seen
        seen.add((pattern, mask))
        d = expected_sequence(pattern, mask)[-1][1]
        assert observations == [*((mask >> i) & 1 for i in range(len(STIMULI))), d]
    assert len(seen) == 576
    return {"stimuli": len(seen), "scope": "forced_selector_final_values_only"}
