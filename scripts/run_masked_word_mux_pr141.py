"""Fresh fixture and pinned corpus; independent local coordinate and truth oracle."""
import argparse
import json
from pathlib import Path
import tempfile
from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS,file_sha
from rtlprep.masked_word_mux_candidates import audit_masked_word_mux
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate
from scripts.rtl_fixtures import load_lock

ROOT=Path(__file__).resolve().parents[1]
TOP="masked_word_mux_pr141"
FIXTURE=ROOT/"tests/fixtures/masked_word_mux_pr141.sv"
def ptr(ast,path):
    x=ast
    for part in path.split("/")[1:]:
        x=x[int(part)] if isinstance(x,list) else x[part.replace("~1","/").replace("~0","~")]
    return x

def verify(row,owner,ast):
    c=row["candidate"];target=owner+".accumulator";a=owner+".dot_short_op_b_ext";b=owner+".dot_op_c_i"
    s=owner+".is_clpx_i";i=owner+".clpx_img_i"
    assert row["instance"]==owner and row["context"]=="continuous"
    assert c["target"]["signal"]==target and c["target"]["bits_lsb_first"]==list(range(32))
    assert c["masked_word"]["signal"]==a and c["signed_word"]["signal"]==b
    assert c["control_coordinates"]==[{"signal":s,"bit":0},{"signal":i,"bit":0}]
    assert c["conversion_chain"]==[{"kind":"$signed","type":"logic signed[31:0]"},{"kind":"conversion","type":"logic[31:0]"}]
    assert c["mask"]=={"operator":"BinaryAnd","inversion":"BitwiseNot","replication":32}
    assert c["model_domain"]=="defined_binary_inputs_only" and c["permanent_constant"]=="not_inferred"
    assert all(c[k]=="not_proven" for k in ("functional_influence","guard_feasibility","priority","timing"))
    node=ptr(ast,row["ast_path"]);rhs=node["right"];rep=rhs["left"]["right"];call=rhs["right"]["operand"]
    assert rep["count"]["value"]=="32" and rep["concat"]["operands"][0]["op"]=="BitwiseNot"
    # Independent declaration lookup in the exact instance.
    paths=row["ast_path"].split("/")
    inst=[ptr(ast,"/".join(paths[:k+1])) for k in range(1,len(paths)) if isinstance(ptr(ast,"/".join(paths[:k+1])),dict)
          and ptr(ast,"/".join(paths[:k+1])).get("kind")=="Instance"][-1]
    direct=inst["body"]["members"]
    refs=[(node["left"],target),(rhs["left"]["left"],a),(call["arguments"][0],b),
          (rhs["conditions"][0]["expr"],s),(rep["concat"]["operands"][0]["operand"],i)]
    symbols=set()
    for expr,signal in refs:
        addr,name=expr["symbol"].split(" ",1);symbols.add(addr)
        assert signal==owner+"."+name
        matches=[m for m in direct if m.get("kind") in ("Variable","Net") and str(m.get("addr"))==addr
                 and m.get("name")==name and m.get("type")==expr["type"]]
        assert len(matches)==1
    assert len(symbols)==5
    def pairs(source):return [{"source":source,"source_bit":j,"target":target,"target_bit":j,"role":"positional"} for j in range(32)]
    branches=c["branches"]
    assert branches==[{"name":"signed_copy","guard_levels":[[0,0],[0,1]],"pairs":pairs(b),"local_values":[]},
                      {"name":"masked_copy","guard_levels":[[1,0]],"pairs":pairs(a),"local_values":[]},
                      {"name":"masked_zero","guard_levels":[[1,1]],"pairs":[],
                       "local_values":[{"target":target,"target_bit":j,"value":0} for j in range(32)]}]
    expected=["signed_copy","signed_copy","masked_copy","masked_zero"]
    assert c["truth_table"]==[{"levels":[j//2,j%2],"branch":v} for j,v in enumerate(expected)]
    words=[0,0xffffffff,*[1<<j for j in range(32)],*[0xffffffff^(1<<j) for j in range(32)]]
    checks=0
    for sel in (0,1):
        for img in (0,1):
            branch=[x for x in branches if [sel,img] in x["guard_levels"]]
            assert len(branch)==1;branch=branch[0]
            for av in words:
                for bv in words:
                    v=0;data={a:av,b:bv}
                    for p in branch["pairs"]:v|=((data[p["source"]]>>p["source_bit"])&1)<<p["target_bit"]
                    for p in branch["local_values"]:v|=p["value"]<<p["target_bit"]
                    assert v==(bv if sel==0 else av*(1-img));checks+=1
    assert checks==17424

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
        report=audit_masked_word_mux(ast,idx,graph)
        assert before=={k:file_sha(folder/k) for k in INPUTS}
        counts=report["counts"]
        assert report["historical_replay_exact"] and not report["historical_graph_promoted"] and not counts["truncated"] and report["new_historical_edges"]==0
        n=0 if name=="alu" else 1
        assert tuple(counts[k] for k in ("roots","supported","partial","potential_pairs","local_value_records","truth_rows","control_coordinates"))==(n,n,0,64*n,32*n,4*n,2*n),report["partial_reasons"]
        ids=[]
        if name!="fixture":
            expected=(479,254,225,477) if name=="alu" else (1199,531,668,2842)
            assert tuple(graph["bit_dependency_graph"]["counts"][k] for k in ("assignments","supported","partial","edges"))==expected
            ids=[r["flat_assignment_id"] for r in report["items"]]
            assert ids==([804] if name=="core" else []) and all(r["historical_residual"] for r in report["items"])
        for row in report["items"]:
            owner=TOP if name=="fixture" else "cv32e40p_core.ex_stage_i.mult_i"
            if name=="core":
                assert row["source"]["line"]==303 and row["source"]["file"].endswith("cv32e40p_mult.sv")
            verify(row,owner,ast)
        detail=run/(name+".masked-word-mux.json");detail.write_text(json.dumps(report,indent=2),encoding="utf-8")
        summary["cases"].append({"name":name,"new_historical_residual_ids":ids,"counts":counts,
            "historical_unchanged":True,"input_sha256":before,"detail_file":detail.name,"detail_sha256":file_sha(detail)})
        save()
    try:
        extract(run/"fixture",TOP,[FIXTURE]);case("fixture",run/"fixture")
        counts,_=simulate([FIXTURE],TOP,"rtlprep.sim_tests.masked_word_mux_pr141",run/"simulation")
        assert (counts["tests"],counts["passed"],counts["failed"],counts["skipped"])==(1,1,0,0)
        summary["simulation"]={"status":"passed","vectors":17424,"checks":17424}
        ref=Path(reference) if reference else Path(diagnostics(run/"reference"))
        d=json.loads(ref.read_text());assert d["status"]=="passed"
        case("alu",ref.parent/"alu");case("core",Path(d["core_reference_report"]).parent/"static")
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:3000];raise
    finally:
        save();print("PR141",summary["status"],"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--reference",type=Path)
    a=p.parse_args();execute(a.out,a.reference)
