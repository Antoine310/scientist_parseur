"""Fresh fixture and pinned corpus; independent local coordinate and truth oracle."""
import argparse
import json
from pathlib import Path
import tempfile
from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS,file_sha
from rtlprep.generated_bit_nba_candidates import audit_generated_bit_nba
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate
from scripts.rtl_fixtures import load_lock

ROOT=Path(__file__).resolve().parents[1]
TOP="generated_bit_nba_pr140"
FIXTURE=ROOT/"tests/fixtures/generated_bit_nba_pr140.sv"
NEGATIVE_TOP="generated_bit_nba_narrow_reset_pr140"
NEGATIVE_FIXTURE=ROOT/"tests/fixtures/generated_bit_nba_narrow_reset_pr140.sv"
EXPECTED={103:(0,100),104:(2,101),105:(3,102)}

def ptr(ast,path):
    x=ast
    for part in path.split("/")[1:]:
        x=x[int(part)] if isinstance(x,list) else x[part.replace("~1","/").replace("~0","~")]
    return x

def verify(ast,row,owner,target,source,bit,reset_id,graph):
    c=row["candidate"];dst=owner+"."+target;src=owner+"."+source
    assert row["instance"]==owner and row["context"]=="AlwaysFF"
    assert c["source"]==src and c["target"]==dst and c["bit"]==bit
    assert c["pairs"]==[{"source":src,"source_bit":bit,"target":dst,"target_bit":bit,"role":"event_local_sampled_copy"}]
    assert c["guaranteed_cycles"] is None and c["global_writer_completeness"]=="not_proven"
    assert c["events"]==[{"edge":"PosEdge","signal":owner+".clk"},{"edge":"NegEdge","signal":owner+".rst_n"}]
    assert c["reset_value"]==1 and c["reset_signal"]==owner+".rst_n"
    assert c["truth_table"]==[{"reset_level":r,"source_value":d,"scheduled_value":int(not r or d)}
                              for r in range(2) for d in range(2)]
    # Independent declaration lookup from occurrence prefixes (not producer scope_constants).
    node=ptr(ast,row["ast_path"]);scope=c["generate_scope"]
    tokens=row["ast_path"].split("/");prefixes=[]
    for i in range(1,len(tokens)):
        p="/".join(tokens[:i+1]);v=ptr(ast,p)
        if isinstance(v,dict) and v.get("kind") in ("GenerateBlockArray","GenerateBlock","ProceduralBlock"):
            prefixes.append((p,v))
    arr,it,branch,proc=prefixes[-4:]
    assert arr[0]==scope["array_ast_path"] and it[0]==scope["iteration_ast_path"] and branch[0]==scope["branch_ast_path"]
    assert proc[0]==c["process_ast_path"] and it[1]["isUninstantiated"] is False and branch[1]["isUninstantiated"] is False
    decl=ptr(ast,scope["parameter_ast_path"]);assert int(decl["value"])==bit==scope["value"]
    assert decl["name"]==scope["parameter"] and decl["isLocal"]
    symbol=str(decl["addr"])+" "+decl["name"]
    assert node["left"]["selector"]["symbol"]==node["right"]["selector"]["symbol"]==symbol
    reset=ptr(ast,c["reset_ast_path"]);assert reset["left"]["selector"]["symbol"]==symbol
    rhs=reset["right"];assert rhs["kind"]=="Conversion" and rhs["type"]=="logic"
    inner=rhs["operand"];assert inner["kind"]=="Conversion" and inner["type"]=="logic[31:0]"
    leaf=inner["operand"];assert leaf["kind"]=="IntegerLiteral" and leaf["type"]=="bit[31:0]" and leaf["value"]=="32'd1"
    assert reset["left"]["value"]["symbol"]==node["left"]["value"]["symbol"]
    assert proc[1]["body"]["stmt"]["ifTrue"]["expr"] is reset and proc[1]["body"]["stmt"]["ifFalse"]["expr"] is node
    if reset_id is not None:assert c["reset_flat_assignment_id"]==reset_id
    for i,k in ((row["flat_assignment_id"],"historical_guards"),(c["reset_flat_assignment_id"],"reset_historical_guards")):
        assert c[k]==graph["bit_accesses"]["items"][i]["guards"]
    # Independent AST walk in exact instance, matching exact target symbol.
    instances=[("/".join(tokens[:i+1]),ptr(ast,"/".join(tokens[:i+1]))) for i in range(1,len(tokens))]
    ip,instance=[(p,v) for p,v in instances if isinstance(v,dict) and v.get("kind")=="Instance"][-1]
    dst_symbol=node["left"]["value"]["symbol"];found=[]
    def visit(v,q):
        if isinstance(v,list):
            for i,x in enumerate(v):visit(x,q+"/"+str(i))
        elif isinstance(v,dict):
            if v.get("kind")=="GenerateBlock" and v.get("isUninstantiated") is True:return
            if v.get("kind")=="Instance":return
            if v.get("kind")=="Assignment":
                l=v.get("left",{});b=l.get("value",{}) if l.get("kind")=="ElementSelect" else l
                if b.get("kind")=="NamedValue" and b.get("symbol")==dst_symbol:found.append(q)
            for k,x in v.items():
                if isinstance(x,(dict,list)):visit(x,q+"/"+k.replace("~","~0").replace("/","~1"))
    visit(instance["body"],ip+"/body")
    sites=c["observed_direct_target_sites"]
    assert len(found)==35 and {w["ast_path"] for w in sites}==set(found)
    assert sum(w["context"]=="AlwaysFF" for w in sites)==6 and sum(w["context"]=="continuous" for w in sites)==29
    assert {w["historical_selection"]["index"] for w in sites if w["context"]=="AlwaysFF"}=={0,2,3}
    assert {w["historical_selection"]["index"] for w in sites if w["context"]=="continuous"}==set(range(32))-{0,2,3}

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
        report=audit_generated_bit_nba(ast,idx,graph)
        assert before=={k:file_sha(folder/k) for k in INPUTS}
        counts=report["counts"]
        assert report["historical_replay_exact"] and not report["historical_graph_promoted"] and not counts["truncated"] and report["new_historical_edges"]==0
        n=0 if name=="alu" else 3
        expected_counts=(3,0,3,0,0) if name=="negative_fixture" else (n,n,0,n,4*n)
        assert tuple(counts[k] for k in ("roots","supported","partial","potential_pairs","truth_rows"))==expected_counts,report["partial_reasons"]
        good=[r for r in report["items"] if "candidate" in r]
        ids=[]
        if name=="negative_fixture":
            assert report["partial_reasons"]=={"historical_reset_disagreement":3}
            # Preserve the original narrow-reset refusal, not an arbitrary failure.
            flat=graph["bit_dependency_graph"]["items"];access=graph["bit_accesses"]["items"]
            bits=set()
            for row in report["items"]:
                i=row["flat_assignment_id"]
                assert row["historical_residual"] and flat[i]["coverage"]=="partial"
                bit=access[i]["target_selection"]["index"];bits.add(bit)
                reset=ptr(ast,row["ast_path"].rsplit("/ifFalse/expr",1)[0]+"/ifTrue/expr")
                assert reset["right"]["kind"]=="Conversion" and reset["right"]["operand"]["type"]=="bit[0:0]"
                assert reset["right"]["operand"]["value"] in ("1'b1","1'd1")
                matches=[j for j,r in enumerate(access) if r["target"]==access[i]["target"]
                         and r["target_selection"]=={"kind":"bit","index":bit}
                         and r.get("guards")==[{"kind":"if","branch":"then","condition_ast_kind":"UnaryOp"}]]
                assert len(matches)==1
                j=matches[0]
                assert flat[j]["coverage"]=="partial" and flat[j]["edge_count"]==0 and flat[j]["constant_target_bits"]==[]
                assert flat[j]["reason"]=="unvalidated_ast_positions"
            assert bits=={0,2,3}
        elif name=="fixture":
            assert {r["candidate"]["bit"] for r in good}=={0,2,3}
            for row in good:verify(ast,row,TOP,"q","d",row["candidate"]["bit"],None,graph)
        else:
            expected=(479,254,225,477) if name=="alu" else (1199,531,668,2842)
            assert tuple(graph["bit_dependency_graph"]["counts"][k] for k in ("assignments","supported","partial","edges"))==expected
            ids=sorted(r["flat_assignment_id"] for r in good)
            assert set(ids)==(set(EXPECTED) if name=="core" else set()) and all(r["historical_residual"] for r in good)
            for row in good:
                i=row["flat_assignment_id"];bit,ri=EXPECTED[i]
                assert row["source"]["line"]==1530 and row["source"]["file"].endswith("cv32e40p_cs_registers.sv")
                verify(ast,row,"cv32e40p_core.cs_registers_i","mcountinhibit_q","mcountinhibit_n",bit,ri,graph)
        detail=run/(name+".generated-bit-nba.json");detail.write_text(json.dumps(report,indent=2),encoding="utf-8")
        summary["cases"].append({"name":name,"new_historical_residual_ids":ids,"counts":counts,
            "historical_unchanged":True,"input_sha256":before,"detail_file":detail.name,"detail_sha256":file_sha(detail)})
        save()
    try:
        extract(run/"negative_fixture",NEGATIVE_TOP,[NEGATIVE_FIXTURE]);case("negative_fixture",run/"negative_fixture")
        extract(run/"fixture",TOP,[FIXTURE]);case("fixture",run/"fixture")
        counts,_=simulate([FIXTURE],TOP,"rtlprep.sim_tests.generated_bit_nba_pr140",run/"simulation")
        assert (counts["tests"],counts["passed"],counts["failed"],counts["skipped"])==(1,1,0,0)
        summary["simulation"]={"status":"passed","data_vectors":66,"checks":268}
        ref=Path(reference) if reference else Path(diagnostics(run/"reference"))
        d=json.loads(ref.read_text());assert d["status"]=="passed"
        case("alu",ref.parent/"alu");case("core",Path(d["core_reference_report"]).parent/"static")
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:3000];raise
    finally:
        save();print("PR140",summary["status"],"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--reference",type=Path)
    a=p.parse_args();execute(a.out,a.reference)
