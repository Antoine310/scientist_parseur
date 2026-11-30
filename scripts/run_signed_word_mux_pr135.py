"""Fresh fixture and pinned corpus; independent local coordinate and truth oracle."""
import argparse
import json
from pathlib import Path
import tempfile
from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS,file_sha
from rtlprep.signed_word_mux_candidates import audit_signed_word_mux
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate
from scripts.rtl_fixtures import load_lock

ROOT=Path(__file__).resolve().parents[1]
TOP="signed_word_mux_pr135"
FIXTURE=ROOT/"tests/fixtures/signed_word_mux_pr135.sv"
EXPECTED={"alu":{401},"core":{723}}
def verify(row,owner,name):
    c=row["candidate"];target=owner+".shift_op_a_32";word=owner+".shift_op_a";gate=owner+".shift_arithmetic"
    assert row["instance"]==owner and row["context"]=="continuous"
    assert c["family"]==row["family"]=="enum_duplicate_or_gated_sign"
    assert c["target"]["signal"]==target and c["target"]["bits_lsb_first"]==list(range(64))
    assert c["target"]["outer_packed_indices"]==[]
    assert c["word"]["signal"]==word and c["word"]["bits_lsb_first"]==list(range(32))
    assert c["gate"]["signal"]==gate and c["gate"]["bits_lsb_first"]==[0]
    g=c["enum_guard"]
    assert g["signal"]==owner+".operator_i" and g["width"]==7
    assert g["enum_type"]==("pr135_pkg::opcode_e" if name=="fixture" else "cv32e40p_pkg::alu_opcode_e")
    assert g["matched_encodings"]==[38] and len(g["comparisons"])==1
    assert g["comparisons"][0]["name"]==("OP_ROR" if name=="fixture" else "ALU_ROR")
    assert g["comparisons"][0]["value"]==38 and g["reachability"]=="not_proven"
    assert c["conversion_chain"]==[{"kind":"concatenation","type":"logic[63:0]"},
          {"kind":"$signed","type":"logic signed[63:0]"},{"kind":"conversion","type":"logic[63:0]"}]
    a,b=c["branches"]
    assert (a["name"],a["enum_matches"],b["name"],b["enum_matches"])==("enum_true",True,"enum_false",False)
    def p(s,i,d,role):return {"source":s,"source_bit":i,"target":target,"target_bit":d,"role":role}
    assert a["pairs"]==[p(word,i%32,i,"positional") for i in range(64)]
    assert b["pairs"]==[p(word,i,i,"positional") for i in range(32)]+[
        p(s,i,d,"gated_sign_input") for d in range(32,64) for s,i in ((gate,0),(word,31))]
    assert a["logic"] is None
    assert b["logic"]=={"operator":"BinaryAnd","coordinates":[{"signal":gate,"bit":0},{"signal":word,"bit":31}],
                         "truth_table":[{"levels":[0,0],"value":0},{"levels":[0,1],"value":0},
                                        {"levels":[1,0],"value":0},{"levels":[1,1],"value":1}],
                         "target_bits_lsb_first":list(range(32,64))}
    assert c["potential_pairs"]==160 and c["truth_rows"]==4
    assert c["model_domain"]=="defined_binary_inputs_only" and c["permanent_constant"]=="not_inferred"
    assert all(c[k]=="not_proven" for k in ("functional_influence","guard_feasibility","priority","timing"))
    # Independent arithmetic oracle for all selector values and walking bits.
    for op in range(128):
        branch=[x for x in c["branches"] if x["enum_matches"]==(op==38)]
        assert len(branch)==1
        for en in (0,1):
            for v in [0,0xffffffff,*[1<<i for i in range(32)],*[0xffffffff^(1<<i) for i in range(32)]]:
                result=0
                bits={word:v,gate:en}
                for p_ in branch[0]["pairs"]:
                    if p_["role"]=="positional":
                        result|=((bits[p_["source"]]>>p_["source_bit"])&1)<<p_["target_bit"]
                if branch[0]["logic"] is not None:
                    logic=branch[0]["logic"]
                    levels=[(bits[x["signal"]]>>x["bit"])&1 for x in logic["coordinates"]]
                    value=next(x["value"] for x in logic["truth_table"] if x["levels"]==levels)
                    for bit in logic["target_bits_lsb_first"]:result|=value<<bit
                upper=v if op==38 else (0xffffffff if en and v>=2**31 else 0)
                assert result==upper*2**32+v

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
        report=audit_signed_word_mux(ast,idx,graph)
        assert before=={k:file_sha(folder/k) for k in INPUTS}
        counts=report["counts"]
        assert report["historical_replay_exact"] and not report["historical_graph_promoted"] and not counts["truncated"] and report["new_historical_edges"]==0
        assert (counts["roots"],counts["supported"],counts["partial"],counts["potential_pairs"],counts["truth_rows"])==(1,1,0,160,4),report["partial_reasons"]
        row=report["items"][0]
        owner=TOP if name=="fixture" else ("cv32e40p_alu" if name=="alu" else "cv32e40p_core.ex_stage_i.alu_i")
        verify(row,owner,name)
        ids=[]
        if name!="fixture":
            expected=(479,254,225,477) if name=="alu" else (1199,531,668,2842)
            assert tuple(graph["bit_dependency_graph"]["counts"][k] for k in ("assignments","supported","partial","edges"))==expected
            ids=[row["flat_assignment_id"]]
            assert set(ids)==EXPECTED[name] and row["historical_residual"]
        detail=run/(name+".signed-word-mux.json");detail.write_text(json.dumps(report,indent=2),encoding="utf-8")
        summary["cases"].append({"name":name,"new_historical_residual_ids":ids,"counts":counts,
            "historical_unchanged":True,"input_sha256":before,"detail_file":detail.name,"detail_sha256":file_sha(detail)})
        save()
    try:
        extract(run/"fixture",TOP,[FIXTURE]);case("fixture",run/"fixture")
        counts,_=simulate([FIXTURE],TOP,"rtlprep.sim_tests.signed_word_mux_pr135",run/"simulation")
        assert (counts["tests"],counts["passed"],counts["failed"],counts["skipped"])==(1,1,0,0)
        summary["simulation"]={"status":"passed","vectors":16896,"checks":16896}
        ref=Path(reference) if reference else Path(diagnostics(run/"reference"))
        d=json.loads(ref.read_text());assert d["status"]=="passed"
        case("alu",ref.parent/"alu");case("core",Path(d["core_reference_report"]).parent/"static")
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:3000];raise
    finally:
        save();print("PR135",summary["status"],"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--reference",type=Path)
    a=p.parse_args();execute(a.out,a.reference)
