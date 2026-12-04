"""Independent source census for the single CV32E40P controller process."""
from collections import Counter
import re

from scripts.cv32e40p_pr63 import EXTRA_BLOBS, blob_bytes
from scripts.oracle_non_selection_literal_mux_pr168 import fingerprint

CONTROLLER = "rtl/cv32e40p_controller.sv"
TARGET = "cv32e40p_core.id_stage_i.controller_i.ctrl_fsm_ns"
PROCESS_BODY = (256, 1263)
DECODE_BODY = (429, 713)
DIRECT_ASSIGNMENT = re.compile(r"^\s*ctrl_fsm_ns\s*=")


def source_census(root):
    data = (root / CONTROLLER).read_bytes()
    assert blob_bytes(data) == EXTRA_BLOBS[CONTROLLER]
    text = data.decode().splitlines()
    lo, hi = PROCESS_BODY
    assert text[lo - 1].strip() == "always_comb" and text[hi - 1].strip() == "end"
    start, end = DECODE_BODY
    assert text[start - 1].strip() == "DECODE:" and text[end - 1].strip() == "end"
    lines = [i for i in range(lo, hi + 1) if DIRECT_ASSIGNMENT.match(text[i - 1])]
    decode = [i for i in lines if start <= i <= end]
    assert len(lines) == 70 and len(decode) == 20
    return lines, decode


def verify(design, ast, context, report, official):
    from pathlib import PurePath
    from scripts.oracle_non_selection_literal_mux_pr168 import dereference

    counts = Counter(row["status"] for row in report["items"])
    assert report["counts"] == counts
    assert report["new_historical_edges"] == 0 and not report["historical_graph_promoted"]
    assert all(report[k] == "not_proven" for k in ("priority", "cpu_reachability", "timing"))
    if design == "alu":
        assert not context["targets"] and not report["items"]
        return {"counts": {}, "target_rows": 0}
    assert design == "core" and counts == {"reconciled": 1, "outside_contract": 1}
    scoped, refused = report["items"]
    assert scoped["target"] == TARGET
    assert refused == {"target": "cv32e40p_core.id_stage_i.decoder_i.csr_op_o", "status": "outside_contract",
                       "reason": "writer_process_requires_always_comb"}
    writers = {site["ast_path"]: site for g in context["targets"] if g["target"] == TARGET
               for site in g["observed_direct_sites"]}
    lines, decode = source_census(official)
    root = dereference(ast, scoped["process_ast_path"])
    assert root["procedureKind"] == "AlwaysComb" and root["source_line"] == PROCESS_BODY[0]
    assert root["body"]["source_line_end"] == PROCESS_BODY[1]
    listed = [*scoped["unguarded_prefix"], *(p for g in scoped["case_writers"] for p in g["writers"])]
    assert len(set(listed)) == len(listed) == scoped["direct_writer_count"] == 70
    assert scoped["process_assignments"] == 373 and set(listed) == writers.keys()
    raw = []
    for path in listed:
        node = dereference(ast, path)
        assert PurePath(node["source_file_start"]).name == "cv32e40p_controller.sv"
        line = node["source_line_start"]
        assert node["isNonBlocking"] is False and node["kind"] == "Assignment"
        assert writers[path]["source"]["line"] == line
        raw.append([line, path])
    assert sorted(i[0] for i in raw) == lines
    assert [writers[p]["source"]["line"] for p in scoped["unguarded_prefix"]] == [285]
    decode_group, = [g for g in scoped["case_writers"] if g["selector_values"] == [5]]
    assert sorted(writers[p]["source"]["line"] for p in decode_group["writers"]) == decode
    assert len(scoped["case_writers"]) == 17
    return {"counts": dict(counts), "target_rows": 70, "decode_rows": len(decode),
            "source_blob": EXTRA_BLOBS[CONTROLLER], "inventory_sha256": fingerprint(raw)}
