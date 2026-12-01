"""Fresh fixture and pinned corpus; independent local coordinate and truth oracle."""
import argparse
import json
from pathlib import Path
import tempfile
from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS,file_sha
from rtlprep.fifo_read_candidates import audit_fifo_read
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate
from scripts.rtl_fixtures import load_lock

ROOT=Path(__file__).resolve().parents[1]
TOP="fifo_read_pr144"
FIXTURE=ROOT/"tests/fixtures/fifo_read_pr144.sv"
from scripts.run_csr_local_pr142 import ptr

def val(raw):
    # Independent decoder for the observed nonnegative sized or decimal tags.
    s=str(raw)
    if "'" not in s:return int(s)
    w,rest=s.split("'",1);assert int(w)<=32
    assert rest[0] in "bdh"
    v=int(rest[1:],{"b":2,"d":10,"h":16}[rest[0]])
    assert 0<=v<(1<<int(w))
    return v

def verify(row,name,ast,graph):
    c=row["candidate"];owner=row["instance"];n=ptr(ast,row["ast_path"]);r=n["right"]
    expected_owner=TOP+".dut_i" if name=="fixture" else "cv32e40p_core.if_stage_i.prefetch_buffer_i.fifo_i"
    assert owner==expected_owner and row["context"]=="AlwaysComb" and row["family"]=="depth_two_packed_fifo_read"
    assert c["family"]==row["family"] and c["model_domain"]=="defined_binary_inputs_only"
    assert c["permanent_constant"]=="not_inferred" and c["observation"]=="rhs_at_assignment_evaluation_not_final_target"
    assert all(c[k]=="not_proven" for k in ("functional_influence","guard_feasibility","priority","timing","writer_completeness","fifo_state_or_occupancy"))
    assert (c["potential_pairs"],c["local_value_records"],c["truth_rows"],len(c["control_coordinates"]))==(64,0,2,1)
    paths=row["ast_path"].split("/")
    prefixes=[("/".join(paths[:i+1]),ptr(ast,"/".join(paths[:i+1]))) for i in range(1,len(paths))]
    instances=[v for _,v in prefixes if isinstance(v,dict) and v.get("kind")=="Instance"]
    assert len(instances)>=2
    direct=instances[-1]["body"]["members"];parent=instances[-2]["body"]["members"]
    def declaration(expr,members,kind_,typ,nm):
        assert expr["kind"]=="NamedValue" and expr["type"]==typ
        addr,name=expr["symbol"].split(" ",1);assert name==nm
        found=[m for m in members if m.get("kind") in kind_ and str(m.get("addr"))==addr
               and m.get("name")==nm and m.get("type")==typ]
        assert len(found)==1,(expr,found)
        return found[0]
    def tags(e,expected):
        if "constant" in e:assert val(e["constant"])==expected
    def literal_conversion(e,typ,v):
        assert e["kind"]=="Conversion" and e["type"]==typ
        leaf=e["operand"];assert leaf["kind"]=="IntegerLiteral" and leaf["type"]=="int" and val(leaf["value"])==v
        tags(leaf,v);tags(e,v)
    assert n["kind"]=="Assignment" and n["isNonBlocking"] is False
    assert n["type"]==r["type"]=="logic[31:0]" and r["kind"]=="ConditionalOp"
    assert len(r["conditions"])==1 and set(r["conditions"][0])=={"expr"}
    cond=r["conditions"][0]["expr"];assert cond["kind"]=="BinaryOp" and cond["op"]=="Equality" and cond["type"]=="bit"
    ref=cond["left"];p=declaration(ref,direct,("Parameter",),"int unsigned","DEPTH")
    assert (p["isPort"],p["isLocal"],p["isBody"])==(True,False,False) and val(p["value"])==2
    init=p["initializer"];assert init["kind"]=="Conversion" and init["type"]=="int unsigned"
    pr=init["operand"];q=declaration(pr,parent,("Parameter",),"logic signed[31:0]","FIFO_DEPTH")
    assert q["addr"]!=p["addr"] and (q["isPort"],q["isLocal"],q["isBody"])==(False,True,True)
    assert val(q["value"])==2
    literal_conversion(q["initializer"],"logic signed[31:0]",2)
    for e in (ref,init,pr):tags(e,2)
    literal_conversion(cond["right"],"int unsigned",0);tags(cond,0)
    assert c["configuration"]=={"value":2,"width":32,"conversion":"nonnegative_signed_to_unsigned_same_width",
        "chain":[{"instance":owner,"parameter":"DEPTH","type":"int unsigned","method":"immediate_parent_reference_through_conversion"},
                 {"instance":owner.rsplit(".",1)[0],"parameter":"FIFO_DEPTH","type":"logic signed[31:0]",
                  "method":"direct_typed_literal_localparam"}]}
    assert c["selected_branch"]=="packed_memory_read" and c["comparison_result"]==0
    alt=r["right"];assert alt["kind"]=="ElementSelect" and alt["type"]=="logic[31:0]"
    for e,t,nm in ((n["left"],"logic[31:0]","data_o"),(r["left"],"logic[31:0]","data_i"),
                   (alt["value"],"logic[1:0][31:0]","mem_q"),(alt["selector"],"logic[0:0]","read_pointer_q")):
        declaration(e,direct,("Net","Variable"),t,nm)
        assert "constant" not in e
    dst,src,bypass,sel=(owner+"."+k for k in ("data_o","mem_q","data_i","read_pointer_q"))
    assert c["target"]["signal"]==dst and c["target"]["bits_lsb_first"]==list(range(32))
    assert c["inactive_bypass"]["endpoint"]["signal"]==bypass and c["inactive_bypass"]["endpoint"]["bits_lsb_first"]==list(range(32))
    assert c["inactive_bypass"]["active_pairs"]==0
    assert c["bank"]=={"signal":src,"type":"logic[1:0][31:0]","declared_shape":[2,32]}
    assert c["selector"]["signal"]==sel and c["selector"]["bits_lsb_first"]==[0]
    assert c["control_coordinates"]==[{"signal":sel,"bit":0}] and c["out_of_range_binary_selector"] is False
    proc=c["control_path"]["process_ast_path"];assert row["ast_path"].startswith(proc+"/body/")
    assert ptr(ast,proc)["procedureKind"]=="AlwaysComb" and c["control_path"]["controls"]==[]
    i=row["flat_assignment_id"];h=graph["bit_dependency_graph"]["items"][i];a=graph["bit_accesses"]["items"][i]
    assert h["target"]==a["target"]==dst and h["coverage"]==a["coverage"]=="partial"
    assert h["edge_count"]==0 and h["constant_target_bits"]==[] and h["reason"]=="partial_bit_access"
    assert not any(e["assignment_id"]==i for e in graph["bit_dependency_graph"]["edges"])
    assert a["target_selection"]=={"kind":"whole"} and a["reason"]=="unsupported_rhs_ConditionalOp"
    assert not h.get("guards") and not a.get("guards") and not h.get("events") and not a.get("events")
    assert len(c["choices"])==2
    mask=0xffffffff;words=[0,mask,*[1<<j for j in range(32)],*[mask^(1<<j) for j in range(32)]]
    checks=0
    for s,choice in enumerate(c["choices"]):
        assert choice=={"selector_value":s,"source_packed_indices":[s],
            "pairs":[{"source":src,"source_packed_indices":[s],"source_bit":j,
                      "target":dst,"target_bit":j,"role":"positional"} for j in range(32)]}
        for v in words:
            for other,inactive in ((0,0),(mask,mask),(v^mask,v),(0x12345678,0xdeadbeef)):
                bank=(v<<(32*s))|(other<<(32*(1-s)))
                vals={src:bank,bypass:inactive,sel:s}
                reconstructed=sum(((vals[p["source"]]>>(32*p["source_packed_indices"][0]+p["source_bit"]))&1)<<p["target_bit"] for p in choice["pairs"])
                assert reconstructed==((bank>>(32*s))&mask)==v;checks+=1
    return checks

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
        report=audit_fifo_read(ast,idx,graph)
        assert before=={k:file_sha(folder/k) for k in INPUTS}
        counts=report["counts"]
        # Keep the raw detail and the case receipt even on a failed assertion.
        detail=run/(name+".fifo-read.json")
        detail.write_text(json.dumps(report,indent=2),encoding="utf-8")
        receipt={"name":name,"counts":counts,"input_sha256":before,
                 "detail_file":detail.name,"detail_sha256":file_sha(detail),"status":"failed",
                 "partial_reasons":report["partial_reasons"]}
        summary["cases"].append(receipt);save()
        assert report["historical_replay_exact"] and not report["historical_graph_promoted"] and not counts["truncated"] and report["new_historical_edges"]==0
        n=0 if name=="alu" else 1
        assert tuple(counts[k] for k in ("roots","supported","partial","potential_pairs","local_value_records","truth_rows","control_coordinates"))==(n,n,0,64*n,0,2*n,n),report["partial_reasons"]
        ids=[];checks=0
        if name!="fixture":
            expected=(479,254,225,477) if name=="alu" else (1199,531,668,2842)
            assert tuple(graph["bit_dependency_graph"]["counts"][k] for k in ("assignments","supported","partial","edges"))==expected
            ids=sorted(r["flat_assignment_id"] for r in report["items"])
            assert ids==([1159] if name=="core" else []) and all(r["historical_residual"] for r in report["items"])
        for row in report["items"]:
            if name=="core":
                assert row["flat_assignment_id"]==1159 and row["source"]["line"]==70 and row["source"]["file"].endswith("cv32e40p_fifo.sv")
            checks+=verify(row,name,ast,graph)
        assert checks==528*n
        receipt.update(status="passed",new_historical_residual_ids=ids,independent_checks=checks,historical_unchanged=True)
        save()
    try:
        extract(run/"fixture",TOP,[FIXTURE]);case("fixture",run/"fixture")
        counts,_=simulate([FIXTURE],TOP,"rtlprep.sim_tests.fifo_read_pr144",run/"simulation")
        assert (counts["tests"],counts["passed"],counts["failed"],counts["skipped"])==(1,1,0,0)
        summary["simulation"]={"status":"passed","vectors":528,"checks":528,"selector_values":2,"words_per_choice":66,"inactive_input_patterns":4}
        ref=Path(reference) if reference else Path(diagnostics(run/"reference"))
        d=json.loads(ref.read_text());assert d["status"]=="passed"
        case("alu",ref.parent/"alu");case("core",Path(d["core_reference_report"]).parent/"static")
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:3000];raise
    finally:
        save();print("PR144",summary["status"],"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--reference",type=Path)
    a=p.parse_args();execute(a.out,a.reference)
