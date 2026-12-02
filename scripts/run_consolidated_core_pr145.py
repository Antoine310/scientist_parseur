"""Replay all 34 scoped producers on a single fresh core reference."""
import argparse
import importlib
import json
from pathlib import Path
import tempfile
from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS,file_sha
from rtlprep.consolidated_core_candidates import audit_consolidated,digest
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.rtl_fixtures import load_lock

ROOT=Path(__file__).resolve().parents[1]
# Fixed registry; no user-supplied imports.
REGISTRY={
96:("addition_candidates","audit_additions"),
97:("zero_extended_additions","audit_zero_extended_additions"),
98:("constant_increments","audit_increments"),
99:("subtraction_candidates","audit_subtractions"),
100:("comparison_candidates","audit_comparisons"),
101:("signed_order_candidates","audit_signed_order"),
111:("logical_candidates","audit_logical"),
112:("shift_candidates","audit_shifts"),
113:("signed_shift_candidates","audit_signed_shifts"),
114:("multiply_candidates","audit_multiplications"),
115:("constant_conversion_candidates","audit_constant_conversions"),
116:("dynamic_conversion_candidates","audit_dynamic_conversions"),
117:("enum_conversion_candidates","audit_enum_conversions"),
118:("state_conversion_candidates","audit_state_conversions"),
119:("decoder_composition_candidates","audit_decoder_composition"),
120:("csr_composition_candidates","audit_csr_composition"),
121:("packed_lane_concat_candidates","audit_packed_lane_concat"),
122:("parameter_mux_candidates","audit_parameter_mux"),
123:("localparam_range_concat_candidates","audit_localparam_range_concat"),
124:("parameter_concat_mux_candidates","audit_parameter_concat_mux"),
125:("arithmetic_range_candidates","audit_arithmetic_range"),
128:("scalar_control_candidates","audit_scalar_control"),
129:("selection_composition_candidates","audit_selection_composition"),
133:("enum_word_mux_candidates","audit_enum_word_mux"),
134:("high_composition_candidates","audit_high_composition"),
135:("signed_word_mux_candidates","audit_signed_word_mux"),
137:("packed_read_mux_candidates","audit_packed_read_mux"),
138:("procedural_bit_copy_candidates","audit_procedural_bit_copy"),
139:("constant_prefix_mux_candidates","audit_constant_prefix_mux"),
140:("generated_bit_nba_candidates","audit_generated_bit_nba"),
141:("masked_word_mux_candidates","audit_masked_word_mux"),
142:("csr_local_candidates","audit_csr_local"),
143:("csr_control_candidates","audit_csr_control"),
144:("fifo_read_candidates","audit_fifo_read"),
}
# Frozen structural admission/refusal oracle independently inventoried from
# native post-PR144 archive 15515885644 (not a semantic truth oracle).
BASELINE_SHA256="eca9ad39d0b1c83e247f56f7c13bce8f5b98a774a39ec21efa0b23ef19049e76"
EXPECTED_COUNTS={"residual_ids":384,"producer_count":34,"matrix_cells":13056,
    "cell_states":{"candidate":415,"refused":235,"not_observed_in_producer":12406},
    "residual_states":{"single_candidate":353,"multiple_candidates_local_value_agreement":31},
    "producer_rows_total":2140,"producer_rows_outside_inventory":1490,
    "local_vector_positions_compared":992,
    "destination_positions_with_occurrence_multiplicity":6583,
    "distinct_destination_coordinates":6119,"overlapping_destination_coordinates":94}


def baseline(result):
    records=[]
    for p in REGISTRY:
        k=f"pr{p}"
        rows=[]
        for r in sorted(result["rows"],key=lambda x:x["assignment_id"]):
            receipt=r["producer_states"][k]
            if receipt["status"]!="not_observed_in_producer":
                rows.append([r["assignment_id"],receipt["status"],receipt.get("reason")])
        records.append([p,rows,result["producer_reports"][k]["rows_outside_residual_inventory"]])
    return digest(records)


def verify(result,residual,graph):
    assert (residual["flat_assignments"],residual["flat_supported"],
            residual["recovered_unique_ids"],residual["residual_count"])==(1199,531,284,384)
    assert residual["syntax_scan_limited_rows"]==0
    assert tuple(graph["bit_dependency_graph"]["counts"][k] for k in ("assignments","supported","partial","edges"))==(1199,531,668,2842)
    assert result["counts"]==EXPECTED_COUNTS,result["counts"]
    assert baseline(result)==BASELINE_SHA256
    rows=result["rows"];assert [r["assignment_id"] for r in rows]==residual["residual_ids"]
    compared=[r for r in rows if r["status"]=="multiple_candidates_local_value_agreement"]
    assert [r["assignment_id"] for r in compared]==list(range(279,310))
    assert all(set(r["candidate_producers"])=={"pr115","pr118"} and r["comparison"]["positions_compared"]==32
               and r["comparison"]["values_lsb_first"]==[0]*32 for r in compared)
    c=result["capture_counts"]
    assert c["ast_occurrences"]==3811 and c["historical_rows"]==1199 and c["historical_attempts"]==3811
    assert c["classification"]=={"captured":1199,"no_selection_syntax_in_operands":2594,
        "selection_gate_missed_syntax":13,"unsupported_target":5}
    assert c["missed_with_call_argument_selection"]==7
    p=result["inventory_partition"];assert tuple(len(p[k]) for k in ("flat_supported_ids","historically_recovered_ids","residual_ids","uncaptured_occurrences"))==(531,284,384,2612)
    assert not result["historical_graph_promoted"] and result["new_historical_edges"]==0


def compare_sibling(root,name,report,before):
    paths=list((root/name).glob("run-*/summary.json"))
    assert len(paths)==1,(name,"ambiguous or missing sibling report")
    p=paths[0];s=json.loads(p.read_text());assert s["status"]=="passed"
    rows=[x for x in s["cases"] if x["name"]=="core"]
    assert len(rows)==1 and rows[0]["input_sha256"]==before,(name,"different input bytes")
    row=rows[0];detail=p.parent/row["detail_file"]
    assert detail.parent==p.parent and detail.is_file()
    if "detail_sha256" in row:assert file_sha(detail)==row["detail_sha256"]
    assert json.loads(detail.read_text())==report,(name,"same reference report disagreement")
    return {"file_sha256":file_sha(detail),"exact":True}


def execute(out,reference=None,reports_root=None):
    out=out.resolve()
    for entry in load_lock():
        root=(ROOT/entry["destination"]).resolve()
        if out==root or out.is_relative_to(root):raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="run-",dir=out));path=run/"summary.json"
    summary={"status":"failed","design_coverage":"not_measured","functional_influence":"not_proven",
             "historical_graph_promoted":False,"sibling_report_comparison":"not_requested"}
    def save():path.write_text(json.dumps(summary,indent=2),encoding="utf-8")
    def write(name,obj):
        p=run/name;p.write_text(json.dumps(obj,indent=2),encoding="utf-8")
        return {"file":name,"sha256":file_sha(p)}
    try:
        assert reports_root is None or reference is not None
        ref=Path(reference) if reference else Path(diagnostics(run/"reference"))
        d=json.loads(ref.read_text());assert d["status"]=="passed"
        folder=Path(d["core_reference_report"]).parent/"static"
        before={k:file_sha(folder/k) for k in INPUTS}
        ast=read_ast(folder/INPUTS[0]);idx=json.loads((folder/INPUTS[1]).read_text());graph=json.loads((folder/INPUTS[2]).read_text())
        producers={f"pr{p}":getattr(importlib.import_module("rtlprep."+m),fn) for p,(m,fn) in REGISTRY.items()}
        result,residual,census,reports=audit_consolidated(ast,idx,graph,producers)
        assert before=={k:file_sha(folder/k) for k in INPUTS}
        result["input_sha256"]=before
        result["baseline_admission_refusal_sha256"]=baseline(result)
        summary["input_sha256"]=before
        summary["reports"]={name:write(name+".producer.json",r) for name,r in reports.items()}
        summary["residual"]=write("pr95.residuals.json",residual)
        summary["capture"]=write("capture.json",census)
        summary["consolidation"]=write("core.consolidated.json",result)
        summary["counts"]=result["counts"];save()
        for name,r in reports.items():
            assert digest(r)==result["producer_reports"][name]["report_sha256"]
        verify(result,residual,graph)
        if reports_root is not None:
            summary["sibling_reports"]={name:compare_sibling(reports_root,name,r,before)
                                       for name,r in {"pr95":residual,"pr102":census,**reports}.items()}
            summary["sibling_report_comparison"]="36_exact_same_input_reports"
        assert before=={k:file_sha(folder/k) for k in INPUTS}
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:3000];raise
    finally:
        save();print("PR145",summary["status"],"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--reference",type=Path);p.add_argument("--reports-root",type=Path)
    a=p.parse_args();execute(a.out,a.reference,a.reports_root)
