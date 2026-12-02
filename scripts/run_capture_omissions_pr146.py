"""Validate PR146 receipts on the same core reference as PR145."""
import argparse
import json
from pathlib import Path
import tempfile
from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS,file_sha
from rtlprep.capture_omissions import audit_omissions
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.rtl_fixtures import load_lock

ROOT=Path(__file__).resolve().parents[1]
EXPECTED={
("cv32e40p_aligner.sv",223):("conditional_condition",1),
("cv32e40p_id_stage.sv",661):("call_argument",1),
("cv32e40p_decoder.sv",2482):("conditional_condition",1),
("cv32e40p_decoder.sv",2489):("conditional_condition",1),
("cv32e40p_decoder.sv",2777):("conditional_condition",1),
("cv32e40p_decoder.sv",2778):("conditional_condition",1),
("cv32e40p_mult.sv",108):("call_argument",1),
("cv32e40p_mult.sv",114):("call_argument",2),
("cv32e40p_mult.sv",271):("call_argument",4),
("cv32e40p_mult.sv",302):("call_argument",1),
("cv32e40p_mult.sv",305):("call_argument",4),
("cv32e40p_mult.sv",312):("call_argument",1),
("cv32e40p_cs_registers.sv",954):("structured_member_setter",6),
("cv32e40p_cs_registers.sv",999):("member_target",1),
("cv32e40p_cs_registers.sv",1002):("member_target",1),
("cv32e40p_cs_registers.sv",1006):("member_target",1),
("cv32e40p_cs_registers.sv",1272):("named_target",1),
("cv32e40p_cs_registers.sv",1273):("named_target",1),
}

def verify(report,census,graph):
    rows=report["items"]
    actual={(Path(r["source"]["file"]).name,r["source"]["line"]):(r["family"],len(r["selection_receipts"])) for r in rows}
    assert len(rows)==len(actual)==18 and actual==EXPECTED,actual
    assert report["counts"]["statuses"]=={"syntax_witness_only":13,"target_still_refused":5}
    assert report["counts"]["selection_receipts"]==sum(n for _,n in EXPECTED.values())
    assert census["counts"]["classification"]=={"captured":1199,"no_selection_syntax_in_operands":2594,
        "selection_gate_missed_syntax":13,"unsupported_target":5}
    assert tuple(graph["bit_dependency_graph"]["counts"][k] for k in ("assignments","supported","partial","edges"))==(1199,531,668,2842)
    assert not report["historical_graph_promoted"] and report["new_historical_edges"]==0

def execute(out,reference=None,reports_root=None):
    out=out.resolve()
    for entry in load_lock():
        root=(ROOT/entry["destination"]).resolve()
        if out==root or out.is_relative_to(root):raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="run-",dir=out)); path=run/"summary.json"
    summary={"status":"failed","sibling_comparison":"not_requested"}
    try:
        assert reports_root is None or reference is not None
        ref=Path(reference) if reference else Path(diagnostics(run/"reference"))
        d=json.loads(ref.read_text());assert d["status"]=="passed"
        folder=Path(d["core_reference_report"]).parent/"static"
        before={k:file_sha(folder/k) for k in INPUTS}
        ast=read_ast(folder/INPUTS[0]);idx=json.loads((folder/INPUTS[1]).read_text());graph=json.loads((folder/INPUTS[2]).read_text())
        report,census=audit_omissions(ast,idx,graph)
        detail=run/"core.omissions.json";detail.write_text(json.dumps(report,indent=2),encoding="utf-8")
        summary.update(input_sha256=before,detail_file=detail.name,detail_sha256=file_sha(detail),counts=report["counts"])
        verify(report,census,graph)
        if reports_root is not None:
            siblings=list((reports_root/"pr145").glob("run-*/summary.json"));assert len(siblings)==1
            s=json.loads(siblings[0].read_text());assert s["status"]=="passed" and s["input_sha256"]==before
            cap=siblings[0].parent/s["capture"]["file"]
            assert file_sha(cap)==s["capture"]["sha256"] and json.loads(cap.read_text())==census
            summary["sibling_comparison"]="pr145_capture_exact"
        assert before=={k:file_sha(folder/k) for k in INPUTS}
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:3000];raise
    finally:
        path.write_text(json.dumps(summary,indent=2),encoding="utf-8")
        print("PR146",summary["status"],"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--reference",type=Path);p.add_argument("--reports-root",type=Path)
    a=p.parse_args();execute(a.out,a.reference,a.reports_root)
