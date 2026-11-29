"""Slang fixture and pinned CV32E40P, exact positive/negative coordinate oracle."""
import argparse
import json
from pathlib import Path
import tempfile
from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.selection_composition_candidates import audit_selection_composition
from rtlprep.scalar_control_candidates import audit_scalar_control
from rtlprep.shared_capture_preparation import _Preparation
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate
from scripts.rtl_fixtures import load_lock

ROOT=Path(__file__).resolve().parents[1]
TOP="selection_composition_pr129"
FIXTURE=ROOT/"tests/fixtures/selection_composition_pr129.sv"
REMAINING={"alu":{25,28,29,30,32,33,66,75,76,77,401},
           "core":{3,8,16,103,104,105,184,313,318,319,321,347,350,351,352,354,355,388,
                   397,398,399,723,804,843,860,862,866,869,902,903,913,914,1041,1042,1043,1159}}
TARGET={"alu":{75,76,77},"core":{318,397,398,399}}
OPCODES=[0,1,2,3,4,5,6,7,8,9,10,11,12,13,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,
         36,37,38,39,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56,57,58,59,62,63,73]

def pair_key(p):
    return (p["source"],tuple(p["source_packed_indices"]),p["source_bit"],p["target"],
            tuple(p["target_packed_indices"]),p["target_bit"],p["role"])

def verify(row,owner,target,family,sources,model):
    x=row["candidate"];dst=owner+"."+target
    assert row["instance"]==owner and row["context"]=="continuous"
    assert x["family"]==row["family"]==family and x["target"]["signal"]==dst
    assert x["target"]["outer_packed_indices"]==[]
    expected={(owner+"."+name,tuple(outer),bit,dst,(),d,role) for name,outer,bit,d,role in sources}
    actual={pair_key(p) for p in x["pairs"]}
    assert len(actual)==len(x["pairs"])==len(expected), (row["flat_assignment_id"],len(actual),len(expected))
    assert actual==expected,(row["flat_assignment_id"],"missing",sorted(expected-actual),"unexpected",sorted(actual-expected))
    assert x["potential_pairs"]==len(expected)
    assert x["target"]["bits_lsb_first"]==sorted({s[3] for s in sources})
    assert x["model"]==model,(row["flat_assignment_id"],x["model"],model)
    assert x["model_domain"]=="defined_binary_inputs_only" and x["permanent_constant"]=="not_inferred"
    assert x["functional_influence"]==x["guard_feasibility"]==x["priority"]==x["timing"]=="not_proven"

def dynamic(row,owner,target,gate,data,sel,side):
    sources=[(gate,[],0,0,"gate")]+[(data,[],i,0,"conditional_data") for i in range(32)]+[(sel,[],i,0,"selector") for i in range(5)]
    verify(row,owner,target,"gated_dynamic_bit",sources,{"operator":"BinaryAnd","selection_operand":side,
        "gate":owner+"."+gate,"data":owner+"."+data,"selector":owner+"."+sel,"selector_width":5,
        "choices":[{"selector_value":i,"data_bit":i} for i in range(32)],
        "out_of_range_binary_selector":False,"gate_zero_local_result":0})

def packed(row,owner,target,source,lane):
    verify(row,owner,target,"fixed_packed_word",[(source,[lane],i,i,"positional") for i in range(5)],
           {"source":owner+"."+source,"outer_index":lane,"inner_bits_lsb_first":list(range(5)),"declared_shape":[32,5]})

def enum(row,owner,target,source,typ,width,codes):
    verify(row,owner,target,"package_enum_bit",[(source,[],0,0,"positional")],
           {"source":owner+"."+source,"enum_type":typ,"base_type":f"logic[{width-1}:0]","width":width,
            "selected_bit":0,"declared_encodings":codes,"reachability":"not_proven"})

def fixture(report):
    good=[r for r in report["items"] if "candidate" in r]
    rows={r["candidate"]["target"]["signal"].rsplit(".",1)[1]:r for r in good}
    assert len(good)==len(rows)==6 and set(rows)=={"gate_l_o","gate_r_o","opcode_o","priv_o","word_low_o","word_high_o"},report["partial_reasons"]
    for name,side in [("gate_l_o",1),("gate_r_o",0)]:
        dynamic(rows[name],TOP,name,"gate_i","data_i","selector_i",side)
    enum(rows["opcode_o"],TOP,"opcode_o","opcode_i","pr129_pkg::opcode_e",7,[0,1,64,127])
    enum(rows["priv_o"],TOP,"priv_o","priv_i","pr129_pkg::priv_e",2,[0,1,2,3])
    packed(rows["word_low_o"],TOP,"word_low_o","words_i",0)
    packed(rows["word_high_o"],TOP,"word_high_o","words_i",31)
    assert report["counts"]["potential_pairs"]==88

def corpus(name,report):
    good=[r for r in report["items"] if "candidate" in r and r["flat_assignment_id"] in REMAINING[name]]
    rows={r["flat_assignment_id"]:r for r in good}
    assert len(good)==len(rows) and set(rows)==TARGET[name],(name,sorted(rows),[(r["flat_assignment_id"],r.get("reason")) for r in report["items"] if r["flat_assignment_id"] in REMAINING[name]])
    offset=0 if name=="alu" else 322
    owner="cv32e40p_alu" if name=="alu" else "cv32e40p_core.ex_stage_i.alu_i"
    enum(rows[75+offset],owner,"div_signed","operator_i","cv32e40p_pkg::alu_opcode_e",7,OPCODES)
    dynamic(rows[76+offset],owner,"extract_sign","extract_is_signed","shift_result","bmask_a_i",1)
    packed(rows[77+offset],owner+".ff_one_i","first_one_o","index_nodes",0)
    if name=="core": enum(rows[318],"cv32e40p_core.cs_registers_i","sec_lvl_o","priv_lvl_q","cv32e40p_pkg::PrivLvl_t",2,[0,1,2,3])
    assert all(r["historical_residual"] for r in good)
    assert sum(r["candidate"]["potential_pairs"] for r in good)==(44 if name=="alu" else 45)
    return sorted(rows)

def execute(out,reference=None):
    out=out.resolve()
    for entry in load_lock():
        root=(ROOT/entry["destination"]).resolve()
        if out==root or out.is_relative_to(root): raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="run-",dir=out)); path=run/"summary.json"
    summary={"status":"failed","cases":[],"historical_graph_promoted":False,"rtl_equivalence":"not_performed"}
    def save(): path.write_text(json.dumps(summary,indent=2),encoding="utf-8")
    def case(name,folder):
        before={k:file_sha(folder/k) for k in INPUTS}
        ast=read_ast(folder/INPUTS[0]); idx=json.loads((folder/INPUTS[1]).read_text()); graph=json.loads((folder/INPUTS[2]).read_text())
        report=audit_selection_composition(ast,idx,graph)
        old=audit_scalar_control(ast,idx,graph)
        preparation=_Preparation(ast,idx,graph)
        assert report==audit_selection_composition(ast,idx,graph,_prepared=preparation)
        assert old==audit_scalar_control(ast,idx,graph,_prepared=preparation)
        assert before=={k:file_sha(folder/k) for k in INPUTS}
        assert report["historical_replay_exact"] and not report["historical_graph_promoted"] and not report["counts"]["truncated"] and report["new_historical_edges"]==0
        detail=run/(name+".selection-composition.json");detail.write_text(json.dumps(report,indent=2),encoding="utf-8")
        ids=[]
        if name=="fixture": fixture(report)
        else:
            expected=(479,254,225,477) if name=="alu" else (1199,531,668,2842)
            assert tuple(graph["bit_dependency_graph"]["counts"][k] for k in ("assignments","supported","partial","edges"))==expected
            ids=corpus(name,report)
        summary["cases"].append({"name":name,"new_historical_residual_ids":ids,"counts":report["counts"],"partial_reasons":report["partial_reasons"],"historical_unchanged":True,"shared_differential_exact":True,"input_sha256":before,"detail_file":detail.name,"detail_sha256":file_sha(detail)})
        save()
    try:
        extract(run/"fixture",TOP,[FIXTURE]); case("fixture",run/"fixture")
        counts,_=simulate([FIXTURE],TOP,"rtlprep.sim_tests.selection_composition_pr129",run/"simulation")
        assert (counts["tests"],counts["passed"],counts["failed"],counts["skipped"])==(1,1,0,0)
        summary["simulation"]={"status":"passed","vectors":4096,"checks":24576}
        ref=Path(reference) if reference else Path(diagnostics(run/"reference"))
        d=json.loads(ref.read_text());assert d["status"]=="passed"
        case("alu",ref.parent/"alu");case("core",Path(d["core_reference_report"]).parent/"static")
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:3000];raise
    finally:
        save(); print("PR129",summary["status"],"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--reference",type=Path)
    a=p.parse_args();execute(a.out,a.reference)
