"""Source and state trajectory oracle for the unforced controller register."""
from scripts.oracle_non_selection_literal_mux_pr168 import fingerprint
from scripts.cv32e40p_pr63 import EXTRA_BLOBS, blob_bytes
from scripts.oracle_writer_inventory_pr195 import CONTROLLER, TARGET

# State encodings from the nominal enum declaration. The sampled D value is
# independent of the post-edge value of the combinational next-state signal.
EDGES = (
    (0, 0, 0, 0),   # rising clock while reset is asserted
    (1, 0, 1, 1),   # RESET to BOOT_SET
    (1, 1, 4, 4),   # BOOT_SET to FIRST_FETCH
    (1, 4, 5, 5),   # FIRST_FETCH to DECODE
    (1, 5, 5, 5),   # DECODE without a valid instruction
    (1, 5, 13, 13), # fence.i under single step
    (1, 13, 12, 12),
    (1, 12, 5, 5),
)
# (reset level, clock level, previous q, q after the change).
HOLDS = (
    (1, 0, 0, 0),   # reset release
    (1, 0, 5, 5),   # changing the combinational result before the next edge
    (0, 0, 5, 0),   # falling reset while the clock is low
    (1, 0, 0, 0),   # second reset release
)
EVENT_ORDER = ("EDGE", "HOLD", "EDGE", "EDGE", "EDGE", "EDGE",
               "HOLD", "EDGE", "EDGE", "EDGE", "HOLD", "HOLD")


def source_events(root):
    data = (root / CONTROLLER).read_bytes()
    assert blob_bytes(data) == EXTRA_BLOBS[CONTROLLER]
    lines = data.decode().splitlines()
    assert lines[1432].strip() == "always_ff @(posedge clk , negedge rst_n)"
    assert lines[1434].strip() == "if ( rst_n == 1'b0 )"
    assert " ".join(lines[1436].split()) == "ctrl_fsm_cs <= RESET;"
    assert " ".join(lines[1448].split()) == "ctrl_fsm_cs <= ctrl_fsm_ns;"
    return EXTRA_BLOBS[CONTROLLER]


def verify(design, ast, report, official):
    from scripts.oracle_non_selection_literal_mux_pr168 import dereference

    assert not report["historical_graph_promoted"] and report["new_historical_edges"] == 0
    assert report["cpu_reachability"] == report["physical_timing"] == "not_proven"
    if design == "alu":
        assert report["items"] == []
        return {"modeled": 0}
    assert design == "core"
    row, = report["items"]
    assert row["status"] == "modeled" and row["width"] == 5
    assert row["sampled_source"] == TARGET and row["target"] == TARGET.replace("ctrl_fsm_ns", "ctrl_fsm_cs")
    assert row["sampling"] == "rhs_before_nba_update"
    root = dereference(ast, row["process_ast_path"])
    assert root["source_line"] == 1433 and root["procedureKind"] == "AlwaysFF"
    events = [(e["edge"], e["signal"].rsplit(".", 1)[-1],
               dereference(ast, e["ast_path"])["symbol"].split(" ", 1)[1]) for e in row["events"]]
    assert events == [("PosEdge", "clk", "clk"), ("NegEdge", "rst_n", "rst_n")]
    pred = dereference(ast, row["reset_condition_ast_path"])
    assert pred["op"] == "Equality" and pred["right"]["constant"] == "1'b0"
    assert row["reset_value"]["member"] == "RESET" and row["reset_value"]["value"] == 0
    sites = []
    for field, line, expected in (("reset_assignment_ast_path", 1437, "RESET"),
                                  ("sample_assignment_ast_path", 1449, "ctrl_fsm_ns")):
        path = row[field]
        node = dereference(ast, path)
        assert node["source_line_start"] == line and node["isNonBlocking"] is True
        assert node["left"]["symbol"].endswith(" ctrl_fsm_cs") and node["right"]["symbol"].endswith(" " + expected)
        sites.append([path, line, expected])
    return {"modeled": 1, "register_sites_sha256": fingerprint(sites), "source_blob": source_events(official)}
