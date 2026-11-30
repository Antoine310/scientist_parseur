"""Fresh fixture and pinned corpus; independent local coordinate and truth oracle."""
import argparse
import json
from pathlib import Path
import tempfile
from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS,file_sha
from rtlprep.procedural_bit_copy_candidates import audit_procedural_bit_copy
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate
from scripts.rtl_fixtures import load_lock

ROOT=Path(__file__).resolve().parents[1]
TOP="procedural_bit_copy_pr138"
FIXTURE=ROOT/"tests/fixtures/procedural_bit_copy_pr138.sv"
EXPECTED={902:("fpu_op_mod",700,7,17),903:("fpu_op_mod",828,6,17),
          913:("scalar_replication_c_o",591,6,3),914:("scalar_replication_c_o",602,6,3)}
REFUSED={900,901,910,911,915}

def ptr(ast,path):
    x=ast
    for part in path.split("/")[1:]:
        x=x[int(part)] if isinstance(x,list) else x[part.replace("~1","/").replace("~0","~")]
    return x

def verify(ast,row,owner,target,depth,writers):
    c=row["candidate"];dst=owner+"."+target;src=owner+".instr_rdata_i"
    assert row["instance"]==owner and row["context"]=="AlwaysComb"
    assert c["family"]==row["family"]=="procedural_fixed_bit_copy"
    assert c["target"]["signal"]==dst and c["target"]["bits_lsb_first"]==[0]
    assert c["source"]["signal"]==src and c["source"]["bits_lsb_first"]==list(range(32))
    assert c["pairs"]==[{"source":src,"source_bit":14,"target":dst,"target_bit":0,"role":"statement_local_copy"}]
    assert c["truth_table"]==[{"source_value":0,"assigned_value":0},{"source_value":1,"assigned_value":1}]
    assert c["observation"]=="rhs_at_assignment_evaluation_not_final_target"
    assert c["potential_pairs"]==1 and c["permanent_constant"]=="not_inferred"
    assert all(c[k]=="not_proven" for k in ("guard_feasibility","priority","writer_completeness","functional_influence","timing"))
    path=c["control_path"];p=path["process_ast_path"]
    assert row["ast_path"].startswith(p+"/body/") and ptr(ast,p)["procedureKind"]=="AlwaysComb"
    assert path["interpretation"]=="syntax_only" and len(path["controls"])==depth
    # Rebuild exact ancestor descriptors independently from pointer prefixes.
    tokens=row["ast_path"].split("/")
    expected=[]
    for i in range(1,len(tokens)-1):
        q="/".join(tokens[:i+1]);v=ptr(ast,q)
        if not isinstance(v,dict):continue
        if v.get("kind")=="Case":
            assert tokens[i+1]=="items" and tokens[i+3]=="stmt"
            j=int(tokens[i+2]);expected.append({"ast_path":q,"kind":"Case","mode":v["condition"],
                "item_index":j,"selector_ast_path":q+"/expr","labels_ast_path":q+f"/items/{j}/expressions"})
        elif v.get("kind")=="Conditional":
            expected.append({"ast_path":q,"kind":"Conditional","branch":tokens[i+1],
                "condition_ast_path":q+"/conditions/0/expr"})
    assert path["controls"]==expected and any(x.get("mode")=="Inside" for x in expected)
    node=ptr(ast,row["ast_path"]);symbol=node["left"]["symbol"]
    found=[]
    def visit(v,q):
        if isinstance(v,list):
            for i,x in enumerate(v):visit(x,q+"/"+str(i))
        elif isinstance(v,dict):
            if v.get("kind")=="Assignment" and v.get("left",{}).get("kind")=="NamedValue" and v["left"].get("symbol")==symbol:
                found.append(q)
            for k,x in v.items():
                if isinstance(x,(dict,list)):visit(x,q+"/"+k.replace("~","~0").replace("/","~1"))
    visit(ptr(ast,p),p)
    assert len(found)==writers and {w["ast_path"] for w in c["observed_whole_target_sites"]}==set(found)
    assert c["writer_observation_scope"]=="exact_named_lhs_in_active_census_only"
    for w in c["observed_whole_target_sites"]:
        assert w["context"]=="AlwaysComb" and w["rhs_kind"]==ptr(ast,w["ast_path"])["right"]["kind"]
    for bit in (0,1):
        for j in range(32):
            word=(bit<<14)|(1<<j if j!=14 else 0)
            assert c["truth_table"][(word>>14)&1]["assigned_value"]==(word//16384)%2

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
        report=audit_procedural_bit_copy(ast,idx,graph)
        assert before=={k:file_sha(folder/k) for k in INPUTS}
        counts=report["counts"]
        assert report["historical_replay_exact"] and not report["historical_graph_promoted"] and not counts["truncated"] and report["new_historical_edges"]==0
        n=0 if name=="alu" else 4
        refused=5 if name=="core" else 0
        assert (counts["roots"],counts["supported"],counts["partial"],counts["potential_pairs"])==(n+refused,n,refused,n),report["partial_reasons"]
        good=[r for r in report["items"] if "candidate" in r]
        ids=[]
        if name=="fixture":
            assert {r["candidate"]["target"]["signal"].rsplit(".",1)[1] for r in good}=={"fpu_op_mod","scalar_replication_c_o"}
            for target,writers in (("fpu_op_mod",4),("scalar_replication_c_o",3)):
                subset=[r for r in good if r["candidate"]["target"]["signal"]==TOP+"."+target]
                assert len(subset)==2
                for row in subset:verify(ast,row,TOP,target,2,writers)
        else:
            expected=(479,254,225,477) if name=="alu" else (1199,531,668,2842)
            assert tuple(graph["bit_dependency_graph"]["counts"][k] for k in ("assignments","supported","partial","edges"))==expected
            ids=sorted(r["flat_assignment_id"] for r in good)
            assert set(ids)==(set(EXPECTED) if name=="core" else set()) and all(r["historical_residual"] for r in good)
            if name=="core":
                assert {r["flat_assignment_id"] for r in report["items"] if "candidate" not in r}==REFUSED
                assert report["partial_reasons"]=={"outside_historical_residual_inventory":5}
                owner="cv32e40p_core.id_stage_i.decoder_i"
                for row in good:
                    target,line,depth,writers=EXPECTED[row["flat_assignment_id"]]
                    assert row["source"]["line"]==line and row["source"]["file"].endswith("cv32e40p_decoder.sv")
                    verify(ast,row,owner,target,depth,writers)
                    assert row["candidate"]["historical_guards"]==graph["bit_accesses"]["items"][row["flat_assignment_id"]]["guards"]
        detail=run/(name+".procedural-bit-copy.json");detail.write_text(json.dumps(report,indent=2),encoding="utf-8")
        summary["cases"].append({"name":name,"new_historical_residual_ids":ids,"counts":counts,
            "historical_unchanged":True,"input_sha256":before,"detail_file":detail.name,"detail_sha256":file_sha(detail)})
        save()
    try:
        extract(run/"fixture",TOP,[FIXTURE]);case("fixture",run/"fixture")
        counts,_=simulate([FIXTURE],TOP,"rtlprep.sim_tests.procedural_bit_copy_pr138",run/"simulation")
        assert (counts["tests"],counts["passed"],counts["failed"],counts["skipped"])==(1,1,0,0)
        summary["simulation"]={"status":"passed","vectors":2112,"checks":4224}
        ref=Path(reference) if reference else Path(diagnostics(run/"reference"))
        d=json.loads(ref.read_text());assert d["status"]=="passed"
        case("alu",ref.parent/"alu");case("core",Path(d["core_reference_report"]).parent/"static")
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:3000];raise
    finally:
        save();print("PR138",summary["status"],"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--reference",type=Path)
    a=p.parse_args();execute(a.out,a.reference)
