"""Fresh fixture and pinned corpus; independent local coordinate and truth oracle."""
import argparse
import json
from itertools import product
from pathlib import Path
import tempfile
from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS,file_sha
from rtlprep.high_composition_candidates import audit_high_composition
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate
from scripts.rtl_fixtures import load_lock

ROOT=Path(__file__).resolve().parents[1]
TOP="high_composition_pr134"
FIXTURE=ROOT/"tests/fixtures/high_composition_pr134.sv"
EXPECTED={"alu":{29,30,32,33},"core":{351,352,354,355}}
NAMES={"PmSel_S","ResInv_SN","BMux_D","ResReg_DN"}


def verify(row,owner,name):
    c=row["candidate"];target=owner+"."+name
    scalar=name in ("PmSel_S","ResInv_SN")
    assert row["instance"]==owner and row["context"]=="continuous"
    assert c["target"]["signal"]==target and c["target"]["outer_packed_indices"]==[]
    assert c["target"]["bits_lsb_first"]==list(range(1 if scalar else 32))
    f,signal={"PmSel_S":("high_scalar_logic","OpA_DI"),"ResInv_SN":("high_scalar_mux","OpA_DI"),
              "BMux_D":("high_word_mux","BReg_DP"),"ResReg_DN":("high_word_zero_mux","ResReg_DP")}[name]
    assert c["family"]==row["family"]==f
    assert c["high_proofs"]==[{"signal":owner+"."+signal,"query":"$high","declared_type":"logic[31:0]",
                             "dimension":1,"value":31,"evidence":"exact_declared_packed_range"}]
    expected_coords={
        "PmSel_S":[("LoadEn_S",0),("OpCode_SI",0),("OpA_DI",31),("OpBSign_SI",0)],
        "ResInv_SN":[("LoadEn_S",0),("OpBIsZero_SI",0),("OpCode_SI",1),("OpCode_SI",0),("OpA_DI",31),("OpBSign_SI",0),("ResInv_SP",0)],
        "BMux_D":[("LoadEn_S",0)],"ResReg_DN":[("LoadEn_S",0),("ResRegEn_S",0)]}[name]
    assert c["coordinates"]==[{"signal":owner+"."+s,"bit":b} for s,b in expected_coords]
    assert c["model_domain"]=="defined_binary_inputs_only" and c["permanent_constant"]=="not_inferred"
    assert all(c[k]=="not_proven" for k in ("functional_influence","guard_feasibility","priority","timing"))
    if scalar:
        def oracle(v):
            if name=="PmSel_S":
                load,op,sa,sb=v
                return int(bool(load and (not op or sa==sb)))
            load,zero,op1,op0,sa,sb,prev=v
            return int(bool((not zero or op1) and op0 and sa!=sb)) if load else prev
        table=[{"levels":list(v),"value":oracle(v)} for v in product((0,1),repeat=len(expected_coords))]
        assert c["truth_table"]==table and c["branches"]==[] and c["local_values"]==0
        assert c["potential_pairs"]==len(c["pairs"])==len(expected_coords)
        assert [(p["source"],p["source_bit"],p["target"],p["target_bit"]) for p in c["pairs"]]==[
            (owner+"."+s,b,target,0) for s,b in expected_coords]
        for i,p in enumerate(c["pairs"]):
            v=p["witness_levels"]
            assert len(v)==len(expected_coords) and all(type(b) is int and b in (0,1) for b in v) and v[i]==0
            flip=v.copy();flip[i]=1;assert oracle(v)!=oracle(flip)
    else:
        pos=lambda s:[(s,i) for i in range(32)]
        shift=lambda s,msb:[(s,i) for i in range(1,32)]+[(msb,0)]
        branches=([("load",[1],pos("OpB_DI")),("shift",[0],shift("BReg_DP","CompInv_SP"))]
            if name=="BMux_D" else [("zero",[1,None],[None]*32),
                ("shift",[0,1],shift("ResReg_DP","ABComp_S")),("previous",[0,0],pos("ResReg_DP"))])
        assert len(c["branches"])==len(branches) and c["truth_table"]==c["pairs"]==[]
        for actual,(label,levels,vector) in zip(c["branches"],branches):
            assert actual["name"]==label and actual["guard_levels"]==levels
            assert actual["pairs"]==[{"source":owner+"."+v[0],"source_bit":v[1],"target":target,"target_bit":i}
                                     for i,v in enumerate(vector) if v is not None]
            assert actual["local_values"]==[{"target":target,"target_bit":i,"value":0}
                                           for i,v in enumerate(vector) if v is None]
        for levels in product((0,1),repeat=len(expected_coords)):
            chosen=[b for b in c["branches"] if all(v is None or v==g for v,g in zip(b["guard_levels"],levels))]
            assert len(chosen)==1
        assert c["potential_pairs"]==64 and c["local_values"]==(32 if name=="ResReg_DN" else 0)


def execute(out,reference=None):
    out=out.resolve()
    for entry in load_lock():
        root=(ROOT/entry["destination"]).resolve()
        if out==root or out.is_relative_to(root):raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="run-",dir=out));path=run/"summary.json"
    summary={"status":"failed","cases":[],"historical_graph_promoted":False,"rtl_equivalence":"not_performed"}
    def save():path.write_text(json.dumps(summary,indent=2),encoding="utf-8")
    def case(name,folder):
        before={k:file_sha(folder/k) for k in INPUTS}
        ast=read_ast(folder/INPUTS[0]);idx=json.loads((folder/INPUTS[1]).read_text());graph=json.loads((folder/INPUTS[2]).read_text())
        report=audit_high_composition(ast,idx,graph)
        assert before=={k:file_sha(folder/k) for k in INPUTS}
        counts=report["counts"]
        assert report["historical_replay_exact"] and not report["historical_graph_promoted"] and not counts["truncated"] and report["new_historical_edges"]==0
        assert (counts["roots"],counts["supported"],counts["partial"],counts["potential_pairs"],counts["local_values"],counts["truth_rows"])==(4,4,0,139,32,144),report["partial_reasons"]
        rows={r["candidate"]["target"]["signal"].rsplit(".",1)[1]:r for r in report["items"]}
        assert len(rows)==4 and set(rows)==NAMES
        owner=TOP if name=="fixture" else ("cv32e40p_alu" if name=="alu" else "cv32e40p_core.ex_stage_i.alu_i")+".alu_div_i"
        for target,row in rows.items():verify(row,owner,target)
        ids=[]
        if name!="fixture":
            expected=(479,254,225,477) if name=="alu" else (1199,531,668,2842)
            assert tuple(graph["bit_dependency_graph"]["counts"][k] for k in ("assignments","supported","partial","edges"))==expected
            ids=sorted(r["flat_assignment_id"] for r in rows.values())
            assert set(ids)==EXPECTED[name] and all(r["historical_residual"] for r in rows.values())
        detail=run/(name+".high-composition.json");detail.write_text(json.dumps(report,indent=2),encoding="utf-8")
        summary["cases"].append({"name":name,"new_historical_residual_ids":ids,"counts":counts,
            "historical_unchanged":True,"input_sha256":before,"detail_file":detail.name,"detail_sha256":file_sha(detail)})
        save()
    try:
        extract(run/"fixture",TOP,[FIXTURE]);case("fixture",run/"fixture")
        counts,_=simulate([FIXTURE],TOP,"rtlprep.sim_tests.high_composition_pr134",run/"simulation")
        assert (counts["tests"],counts["passed"],counts["failed"],counts["skipped"])==(1,1,0,0)
        summary["simulation"]={"status":"passed","vectors":4096,"checks":16384}
        ref=Path(reference) if reference else Path(diagnostics(run/"reference"))
        d=json.loads(ref.read_text());assert d["status"]=="passed"
        case("alu",ref.parent/"alu");case("core",Path(d["core_reference_report"]).parent/"static")
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:3000];raise
    finally:
        save();print("PR134",summary["status"],"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--reference",type=Path)
    a=p.parse_args();execute(a.out,a.reference)
