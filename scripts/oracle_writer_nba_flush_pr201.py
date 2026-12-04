"""Expected standalone-controller trajectories and terminal FLUSH_WB sites."""
from scripts.oracle_non_selection_literal_mux_pr168 import dereference, fingerprint
from scripts.oracle_writer_last_flush_pr200 import LABELS, STIMULI

BOOT = ((0, 0, 0, 0), (1, 0, 1, 1), (1, 1, 4, 4), (1, 4, 5, 5))
DIRECT = ((1, 5, 9, 9),)
THROUGH_EX = ((1, 5, 8, 8), (1, 8, 9, 9))
EXPECTED = (
    ("data_error", 0, 1, 1022, 5, DIRECT),
    ("fetch_error", 0, 2, 1022, 5, DIRECT),
    ("illegal_step", 0, 20, 1052, 12, THROUGH_EX),
    ("ebreak_step", 1, 16, 1063, 12, THROUGH_EX),
    ("ecall_step", 2, 16, 1073, 12, THROUGH_EX),
    ("mret", 4, 0, 1078, 10, THROUGH_EX),
    ("uret", 8, 0, 1082, 10, THROUGH_EX),
    ("dret", 16, 0, 1086, 10, THROUGH_EX),
    ("wfi_pending", 64, 8, 1099, 12, THROUGH_EX),
    ("wfi_wait", 64, 0, 1102, 3, THROUGH_EX),
    ("fence", 128, 0, 1022, 5, THROUGH_EX),
)


def controls(pattern, mask):
    return {n: (pattern >> i) & 1 for i, n in enumerate(LABELS)} | {
        n: (mask >> i) & 1 for i, n in enumerate(STIMULI)}


def verify(ast, observed, report, matrix):
    assert not report["trace_observed"] and report["cpu_reachability"] == "not_proven"
    assert report["new_historical_edges"] == 0
    paths = matrix["rhs_models"]
    result = []
    for i, (sample, item, expected) in enumerate(zip(observed, report["items"], EXPECTED, strict=True)):
        name, labels, mask, line, next_q, ingress = expected
        assert item["sample"] == sample["sample"] == i and item["status"] == "matched"
        assert item["probe"] == sample["probe"] == name and item["matched_readings"] == 14
        assert sample["labels"] == labels and sample["control_mask"] == mask
        assert tuple(map(tuple, sample["ingress"])) == BOOT + ingress
        assert (sample["reset_n"], sample["pre_q"], sample["pre_d"], sample["post_q"]) == (1, 9, next_q, next_q)
        p = item["modeled_final_writer_ast_path"]
        assert p in paths
        writer = dereference(ast, p)
        assert writer["source_line_start"] == line and writer["isNonBlocking"] is False
        nba = dereference(ast, item["sample_nba_ast_path"])
        assert nba["source_line_start"] == 1449 and nba["isNonBlocking"] is True
        assert item["pre_d"] == item["post_q"] == next_q
        result.append([name, labels, mask, line, next_q, ingress])
    found = sorted({row[3] for row in result})
    assert found == matrix["matrix"]["last_writers"]
    return {"matched": len(result), "last_writers": found, "reads_per_front": 14,
            "trajectory_sha256": fingerprint(result)}
