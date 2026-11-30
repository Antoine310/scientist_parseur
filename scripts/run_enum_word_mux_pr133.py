"""Independent branch coordinate oracle, fixture simulation and pinned RTL audits."""
import argparse
import json
from pathlib import Path
import tempfile
from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS,file_sha
from rtlprep.enum_word_mux_candidates import audit_enum_word_mux
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate
from scripts.rtl_fixtures import load_lock

ROOT=Path(__file__).resolve().parents[1]
TOP="enum_word_mux_pr133"
FIXTURE=ROOT/"tests/fixtures/enum_word_mux_pr133.sv"
REMAINING={"alu":{25,28,29,30,32,33,66,401},
           "core":{3,8,16,103,104,105,184,313,319,321,347,350,351,352,354,355,
                   388,723,804,843,860,862,866,869,902,903,913,914,1041,1042,1043,1159}}
TARGET={"alu":{25,28,66},"core":{347,350,388,843}}

def pos(signal,lo=0,hi=32):
    return [(signal,i) for i in range(lo,hi)]

def verify(row,owner,target,family,enum_type,width,enum_signal,encodings,scalar,branches):
    c=row["candidate"];dst=owner+"."+target
    assert row["instance"]==owner and row["context"]=="continuous"
    assert c["family"]==row["family"]==family and c["target"]["signal"]==dst
    assert c["target"]["bits_lsb_first"]==list(range(32)) and c["target"]["outer_packed_indices"]==[]
    guard=c["enum_guard"]
    assert guard["enum_type"]==enum_type and guard["width"]==width
    assert guard["signal"]==owner+"."+enum_signal and guard["matched_encodings"]==sorted(encodings.values())
    assert {x["name"]:x["value"] for x in guard["comparisons"]}==encodings
    assert len(guard["comparisons"])==len(encodings) and guard["comparison"]=="equals_any"
    assert guard["reachability"]=="not_proven" and guard["domain"]=="all_defined_binary_encodings"
    assert c["scalar_guard"]==(owner+"."+scalar if scalar else None)
    pairs=values=0
    assert len(c["branches"])==len(branches)
    for actual,(name,match,level,vector) in zip(c["branches"],branches):
        assert (actual["name"],actual["enum_matches"],actual["scalar_level"])==(name,match,level)
        assert len(vector)==32
        ep=[{"source":owner+"."+v[0],"source_bit":v[1],"target":dst,"target_bit":i}
            for i,v in enumerate(vector) if v is not None]
        ev=[{"target":dst,"target_bit":i,"value":0} for i,v in enumerate(vector) if v is None]
        assert actual["pairs"]==ep and actual["local_values"]==ev,(row["flat_assignment_id"],name)
        pairs+=len(ep);values+=len(ev)
    assert c["potential_pairs"]==pairs and c["local_values"]==values
    assert c["model_domain"]=="defined_binary_inputs_only" and c["permanent_constant"]=="not_inferred"
    assert all(c[k]=="not_proven" for k in ("functional_influence","guard_feasibility","priority","timing"))
    # Independent exhaustive guard partition, including unnamed encodings.
    for op in range(1<<width):
        for gate in range(2) if scalar else (0,):
            chosen=[b for b in c["branches"] if b["enum_matches"]==(op in encodings.values())
                    and (b["scalar_level"] is None or b["scalar_level"]==gate)]
            assert len(chosen)==1,(op,gate,chosen)

def nested(row,owner,target,enum_type,op,abs_name,scalar,a,b,neg):
    verify(row,owner,target,"enum_then_scalar_concat",enum_type,7,op,{abs_name:20},scalar,[
        ("enum_true",True,None,pos(neg)),
        ("enum_false_scalar_true",False,1,pos(a,16,32)+pos(b,0,16)),
        ("enum_false_scalar_false",False,0,pos(a))])

def rounded(row,owner,target,enum_type,width,op,encodings,src):
    verify(row,owner,target,"enum_zero_prefix_mux",enum_type,width,op,encodings,None,[
        ("enum_true",True,None,pos(src,1,32)+[None]),("enum_false",False,None,[None]*32)])

def replicated(row,owner,target,enum_type,op,bins_name,c,sign):
    verify(row,owner,target,"enum_word_or_replicated_bit",enum_type,7,op,{bins_name:42},None,[
        ("enum_true",True,None,pos(c)),("enum_false",False,None,[(sign,0)]*32)])

def fixture(report):
    good=[r for r in report["items"] if "candidate" in r]
    rows={r["candidate"]["target"]["signal"].rsplit(".",1)[1]:r for r in good}
    assert len(good)==len(rows)==4 and set(rows)=={"adder_o","round_o","bins_o","short_o"},report["partial_reasons"]
    e="pr133_pkg::opcode_e"
    nested(rows["adder_o"],TOP,"adder_o",e,"opcode_i","OP_ABS","subrot_i","a_i","b_i","neg_i")
    rounded(rows["round_o"],TOP,"round_o",e,7,"opcode_i",dict(zip(("OP_ADDR","OP_SUBR","OP_ADDUR","OP_SUBUR"),range(28,32))),"mask_i")
    replicated(rows["bins_o"],TOP,"bins_o",e,"opcode_i","OP_BINS","c_i","sign_i")
    rounded(rows["short_o"],TOP,"short_o","pr133_pkg::mul_e",3,"mul_i",{"MUL_IR":3},"short_i")
    assert report["counts"]["potential_pairs"]==222 and report["counts"]["local_values"]==66

def corpus(name,report):
    good=[r for r in report["items"] if "candidate" in r and r["flat_assignment_id"] in REMAINING[name]]
    rows={r["flat_assignment_id"]:r for r in good}
    assert len(good)==len(rows) and set(rows)==TARGET[name],(name,sorted(rows),[(r["flat_assignment_id"],r.get("reason")) for r in report["items"] if r["flat_assignment_id"] in REMAINING[name]])
    offset=0 if name=="alu" else 322
    owner="cv32e40p_alu" if name=="alu" else "cv32e40p_core.ex_stage_i.alu_i"
    e="cv32e40p_pkg::alu_opcode_e"
    nested(rows[25+offset],owner,"adder_op_a",e,"operator_i","ALU_ABS","is_subrot_i","operand_a_i","operand_b_i","operand_a_neg")
    rounded(rows[28+offset],owner,"adder_round_value",e,7,"operator_i",dict(zip(("ALU_ADDR","ALU_SUBR","ALU_ADDUR","ALU_SUBUR"),range(28,32))),"bmask")
    replicated(rows[66+offset],owner,"bextins_and",e,"operator_i","ALU_BINS","operand_c_i","extract_sign")
    if name=="core":
        rounded(rows[843],"cv32e40p_core.ex_stage_i.mult_i","short_round","cv32e40p_pkg::mul_opcode_e",3,"operator_i",{"MUL_IR":3},"short_round_tmp")
    assert all(r["historical_residual"] for r in good)
    assert sum(r["candidate"]["potential_pairs"] for r in good)==(191 if name=="alu" else 222)
    assert sum(r["candidate"]["local_values"] for r in good)==(33 if name=="alu" else 66)
    return sorted(rows)

def execute(out,reference=None):
    out=out.resolve()
    for entry in load_lock():
        root=(ROOT/entry["destination"]).resolve()
        if out==root or out.is_relative_to(root): raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="run-",dir=out));path=run/"summary.json"
    summary={"status":"failed","cases":[],"historical_graph_promoted":False,"rtl_equivalence":"not_performed"}
    def save(): path.write_text(json.dumps(summary,indent=2),encoding="utf-8")
    def case(name,folder):
        before={k:file_sha(folder/k) for k in INPUTS}
        ast=read_ast(folder/INPUTS[0]);idx=json.loads((folder/INPUTS[1]).read_text());graph=json.loads((folder/INPUTS[2]).read_text())
        report=audit_enum_word_mux(ast,idx,graph)
        assert before=={k:file_sha(folder/k) for k in INPUTS}
        assert report["historical_replay_exact"] and not report["historical_graph_promoted"] and not report["counts"]["truncated"] and report["new_historical_edges"]==0
        detail=run/(name+".enum-word-mux.json");detail.write_text(json.dumps(report,indent=2),encoding="utf-8")
        ids=[]
        if name=="fixture": fixture(report)
        else:
            expected=(479,254,225,477) if name=="alu" else (1199,531,668,2842)
            assert tuple(graph["bit_dependency_graph"]["counts"][k] for k in ("assignments","supported","partial","edges"))==expected
            ids=corpus(name,report)
        summary["cases"].append({"name":name,"new_historical_residual_ids":ids,"counts":report["counts"],
            "partial_reasons":report["partial_reasons"],"historical_unchanged":True,"input_sha256":before,
            "detail_file":detail.name,"detail_sha256":file_sha(detail)})
        save()
    try:
        extract(run/"fixture",TOP,[FIXTURE]);case("fixture",run/"fixture")
        counts,_=simulate([FIXTURE],TOP,"rtlprep.sim_tests.enum_word_mux_pr133",run/"simulation")
        assert (counts["tests"],counts["passed"],counts["failed"],counts["skipped"])==(1,1,0,0)
        summary["simulation"]={"status":"passed","vectors":8192,"checks":32768}
        ref=Path(reference) if reference else Path(diagnostics(run/"reference"))
        d=json.loads(ref.read_text());assert d["status"]=="passed"
        case("alu",ref.parent/"alu");case("core",Path(d["core_reference_report"]).parent/"static")
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:3000];raise
    finally:
        save();print("PR133",summary["status"],"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--reference",type=Path)
    a=p.parse_args();execute(a.out,a.reference)
