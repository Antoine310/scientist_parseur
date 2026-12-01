"""Fresh fixture and pinned corpus; independent local coordinate and truth oracle."""
import argparse
import json
from pathlib import Path
import tempfile
from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS,file_sha
from rtlprep.constant_prefix_mux_candidates import audit_constant_prefix_mux
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate
from scripts.rtl_fixtures import load_lock

ROOT=Path(__file__).resolve().parents[1]
TOP="constant_prefix_mux_pr139"
FIXTURE=ROOT/"tests/fixtures/constant_prefix_mux_pr139.sv"
EXPECTED={860:(1237,2),862:(459,3),866:(917,2),869:(941,5)}

def ptr(ast,path):
    x=ast
    for part in path.split("/")[1:]:
        x=x[int(part)] if isinstance(x,list) else x[part.replace("~1","/").replace("~0","~")]
    return x

def verify(ast,row,owner,target,enum,depth,writers):
    c=row["candidate"];dst=owner+"."+target
    assert row["instance"]==owner and row["context"]=="AlwaysComb"
    assert c["target"]["signal"]==dst and c["target"]["bits_lsb_first"]==list(range(6))
    assert c["potential_pairs"]==0 and c["permanent_constant"]=="not_inferred"
    assert all(c[k]=="not_proven" for k in ("guard_feasibility","priority","writer_completeness","functional_influence","timing"))
    g=c["guard"];expected=[8,11,11,11] if enum else [5,7]
    assert g["width"]==(2 if enum else 1) and g["kind"]==("enum_equality" if enum else "scalar")
    fixture=owner==TOP
    expected_guard=("priv_i" if enum else "write_i") if fixture else ("current_priv_lvl_i" if enum else "data_we_ex_i")
    assert g["signal"]==owner+"."+expected_guard
    assert c["control_coordinates"]==[{"signal":g["signal"],"bit":i} for i in range(g["width"])]
    assert [r["assigned_value"] for r in c["truth_table"]]==expected
    assert c["local_value_records"]==6*len(expected)
    for enc,r in enumerate(c["truth_table"]):
        assert r["guard_encoding"]==enc and r["branch"]==("true" if enc==(0 if enum else 1) else "false")
        assert r["bits_lsb_first"]==[(expected[enc]//2**i)%2 for i in range(6)]
    names=(("USER_CALL","MACHINE_CALL") if enum else ("STORE","LOAD")) if fixture else (
        ("EXC_CAUSE_ECALL_UMODE","EXC_CAUSE_ECALL_MMODE") if enum else ("EXC_CAUSE_STORE_FAULT","EXC_CAUSE_LOAD_FAULT"))
    node=ptr(ast,row["ast_path"]);mux=node["right"]["operands"][1]
    # Separate direct declaration scan, no producer package resolver.
    for key,side,name,value in zip(("true_parameter","false_parameter"),("left","right"),names,((8,11) if enum else (7,5))):
        proof=c[key];ref=mux[side];addr,symbol=ref["symbol"].split(" ",1)
        assert symbol==name and proof["parameter"]==name and proof["value"]==value
        packages=[]
        for member in ast["design"]["members"]:
            packages.extend([member] if member.get("kind")=="Package" else
                [x for x in member.get("members",[]) if x.get("kind")=="Package"] if member.get("kind")=="CompilationUnit" else [])
        matches=[(pkg["name"],d) for pkg in packages for d in pkg["members"]
                 if d.get("kind")=="Parameter" and str(d.get("addr"))==addr and d.get("name")==name]
        assert len(matches)==1
        pkg,d=matches[0]
        assert pkg==proof["package"] and d["isLocal"] and d["type"]=="logic[4:0]"
        literal=d["initializer"]["operand"]["value"]
        width,digits=literal.split("'")
        assert width=="5" and int(digits[1:],{"b":2,"d":10}[digits[0].lower()])==value
    path=c["control_path"];p=path["process_ast_path"]
    assert row["ast_path"].startswith(p+"/body/") and ptr(ast,p)["procedureKind"]=="AlwaysComb"
    assert path["interpretation"]=="syntax_only" and len(path["controls"])==depth
    tokens=row["ast_path"].split("/");expected_controls=[]
    for i in range(1,len(tokens)-1):
        q="/".join(tokens[:i+1]);v=ptr(ast,q)
        if not isinstance(v,dict):continue
        if v.get("kind")=="Case":
            assert tokens[i+1]=="items" and tokens[i+3]=="stmt"
            j=int(tokens[i+2]);expected_controls.append({"ast_path":q,"kind":"Case","mode":v["condition"],
                "item_index":j,"selector_ast_path":q+"/expr","labels_ast_path":q+f"/items/{j}/expressions"})
        elif v.get("kind")=="Conditional":
            expected_controls.append({"ast_path":q,"kind":"Conditional","branch":tokens[i+1],
                "condition_ast_path":q+"/conditions/0/expr"})
    assert path["controls"]==expected_controls
    symbol=node["left"]["symbol"];found=[]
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
        report=audit_constant_prefix_mux(ast,idx,graph)
        assert before=={k:file_sha(folder/k) for k in INPUTS}
        counts=report["counts"]
        assert report["historical_replay_exact"] and not report["historical_graph_promoted"] and not counts["truncated"] and report["new_historical_edges"]==0
        n=0 if name=="alu" else 4
        expected_counts=(n,n,0,0,0 if not n else 60,0 if not n else 10,0 if not n else 5)
        assert tuple(counts[k] for k in ("roots","supported","partial","potential_pairs","local_value_records","valuations","control_coordinates"))==expected_counts,report["partial_reasons"]
        good=[r for r in report["items"] if "candidate" in r]
        ids=[]
        if name=="fixture":
            assert sum(r["candidate"]["guard"]["kind"]=="enum_equality" for r in good)==1
            for row in good:
                verify(ast,row,TOP,"cause_o",row["candidate"]["guard"]["kind"]=="enum_equality",1,6)
        else:
            expected=(479,254,225,477) if name=="alu" else (1199,531,668,2842)
            assert tuple(graph["bit_dependency_graph"]["counts"][k] for k in ("assignments","supported","partial","edges"))==expected
            ids=sorted(r["flat_assignment_id"] for r in good)
            assert set(ids)==(set(EXPECTED) if name=="core" else set()) and all(r["historical_residual"] for r in good)
            for row in good:
                i=row["flat_assignment_id"];line,depth=EXPECTED[i]
                assert row["source"]["line"]==line and row["source"]["file"].endswith("cv32e40p_controller.sv")
                verify(ast,row,"cv32e40p_core.id_stage_i.controller_i","csr_cause_o",i==869,depth,12)
                assert row["candidate"]["historical_guards"]==graph["bit_accesses"]["items"][i]["guards"]
        detail=run/(name+".constant-prefix-mux.json");detail.write_text(json.dumps(report,indent=2),encoding="utf-8")
        summary["cases"].append({"name":name,"new_historical_residual_ids":ids,"counts":counts,
            "historical_unchanged":True,"input_sha256":before,"detail_file":detail.name,"detail_sha256":file_sha(detail)})
        save()
    try:
        extract(run/"fixture",TOP,[FIXTURE]);case("fixture",run/"fixture")
        counts,_=simulate([FIXTURE],TOP,"rtlprep.sim_tests.constant_prefix_mux_pr139",run/"simulation")
        assert (counts["tests"],counts["passed"],counts["failed"],counts["skipped"])==(1,1,0,0)
        summary["simulation"]={"status":"passed","vectors":64,"checks":64}
        ref=Path(reference) if reference else Path(diagnostics(run/"reference"))
        d=json.loads(ref.read_text());assert d["status"]=="passed"
        case("alu",ref.parent/"alu");case("core",Path(d["core_reference_report"]).parent/"static")
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:3000];raise
    finally:
        save();print("PR139",summary["status"],"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--reference",type=Path)
    a=p.parse_args();execute(a.out,a.reference)
