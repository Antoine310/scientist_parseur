"""Replay all 26 scoped producers on a single fresh ALU reference."""
import argparse
import importlib
import json
from pathlib import Path
import tempfile
from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS,file_sha
from rtlprep.consolidated_alu_candidates import audit_consolidated,digest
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
}
# Frozen regression oracle independently inventoried from PR135 CI artifacts.
# This is a baseline of producer admission, not a proof of their semantics.
EXPECTED={
97:set(range(258,289)),100:set(range(178,182)),101:set(range(186,190)),
112:{69,408},113:set(range(402,408)),115:set(range(78,110)),
121:{413,414,415,416,437,438,439,440},129:{75,76,77},
133:{25,28,66},134:{29,30,32,33},135:{401},
}
REFUSALS={
96:{i:"unsupported_selection_chain" if i==288 else "nonliteral_selection" for i in range(258,289)},
98:{i:"increment_constant_not_literal" for i in range(258,289)},
100:{i:"comparison_order_or_four_state_outside_scope" for i in range(186,190)},
112:{i:"signed_or_arithmetic_shift_outside_scope" for i in range(402,408)},
}
IDS=set().union(*EXPECTED.values())


def verify(result,residual,graph):
    assert set(residual["residual_ids"])==IDS and len(IDS)==98
    assert (residual["flat_assignments"],residual["flat_supported"],
            residual["recovered_unique_ids"],residual["residual_count"])==(479,254,127,98)
    assert residual["syntax_scan_limited_rows"]==0
    assert tuple(graph["bit_dependency_graph"]["counts"][k] for k in ("assignments","supported","partial","edges"))==(479,254,225,477)
    rows=result["rows"];assert {r["assignment_id"] for r in rows}==IDS and len(rows)==98
    for p in REGISTRY:
        k=f"pr{p}"
        assert {r["assignment_id"] for r in rows if r["producer_states"][k]["status"]=="candidate"}==EXPECTED.get(p,set())
        assert {r["assignment_id"]:r["producer_states"][k]["reason"] for r in rows
                if r["producer_states"][k]["status"]=="refused"}==REFUSALS.get(p,{})
    assert result["counts"]=={"residual_ids":98,"producer_count":26,"matrix_cells":2548,
        "cell_states":{"candidate":98,"refused":72,"not_observed_in_producer":2378},
        "residual_states":{"single_candidate":98},
        "destination_positions_with_occurrence_multiplicity":633,
        "distinct_destination_coordinates":561,"overlapping_destination_coordinates":40}
    c=result["capture_counts"]
    assert c["ast_occurrences"]==612 and c["historical_rows"]==479
    assert c["classification"]=={"captured":479,"no_selection_syntax_in_operands":133}
    assert sum(x["rows_outside_residual_inventory"] for x in result["producer_reports"].values())==83
    assert {r["signal"] for r in result["destination_overlaps"]}=={
        "cv32e40p_alu.shift_right_result","cv32e40p_alu.shuffle_byte_sel"}
    assert not result["historical_graph_promoted"] and result["new_historical_edges"]==0


def compare_sibling(root,name,report,before):
    paths=list((root/name).glob("run-*/summary.json"))
    assert len(paths)==1,(name,"ambiguous or missing sibling report")
    p=paths[0];s=json.loads(p.read_text());assert s["status"]=="passed"
    rows=[x for x in s["cases"] if x["name"]=="alu"]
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
        folder=ref.parent/"alu"
        before={k:file_sha(folder/k) for k in INPUTS}
        ast=read_ast(folder/INPUTS[0]);idx=json.loads((folder/INPUTS[1]).read_text());graph=json.loads((folder/INPUTS[2]).read_text())
        producers={f"pr{p}":getattr(importlib.import_module("rtlprep."+m),fn) for p,(m,fn) in REGISTRY.items()}
        result,residual,census,reports=audit_consolidated(ast,idx,graph,producers)
        assert before=={k:file_sha(folder/k) for k in INPUTS}
        result["input_sha256"]=before
        summary["input_sha256"]=before
        summary["reports"]={name:write(name+".producer.json",r) for name,r in reports.items()}
        summary["residual"]=write("pr95.residuals.json",residual)
        summary["capture"]=write("capture.json",census)
        summary["consolidation"]=write("alu.consolidated.json",result)
        summary["counts"]=result["counts"];save()
        for name,r in reports.items():
            assert digest(r)==result["producer_reports"][name]["report_sha256"]
        verify(result,residual,graph)
        if reports_root is not None:
            summary["sibling_reports"]={name:compare_sibling(reports_root,name,r,before)
                                       for name,r in {"pr95":residual,**reports}.items()}
            summary["sibling_report_comparison"]="27_exact_same_input_reports"
        assert before=={k:file_sha(folder/k) for k in INPUTS}
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:3000];raise
    finally:
        save();print("PR136",summary["status"],"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--reference",type=Path);p.add_argument("--reports-root",type=Path)
    a=p.parse_args();execute(a.out,a.reference,a.reports_root)
