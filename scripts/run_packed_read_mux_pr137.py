"""Fresh fixture and pinned corpus; independent local coordinate and truth oracle."""
import argparse
import json
from pathlib import Path
import tempfile
from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS,file_sha
from rtlprep.dynamic_conversion_candidates import at_pointer
from rtlprep.constant_indices import integer_value
from rtlprep.packed_read_mux_candidates import audit_packed_read_mux
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate
from scripts.rtl_fixtures import load_lock

ROOT=Path(__file__).resolve().parents[1]
TOP="packed_read_mux_pr137"
FIXTURE=ROOT/"tests/fixtures/packed_read_mux_pr137.sv"
EXPECTED={"alu":set(),"core":{1041,1042,1043}}
def verify(row,owner,port):
    c=row["candidate"];target=owner+f".rdata_{port}_o";addr=owner+f".raddr_{port}_i"
    assert row["instance"]==owner and row["context"]=="continuous"
    assert c["family"]==row["family"]=="packed_two_bank_read"
    assert c["target"]["signal"]==target and c["target"]["bits_lsb_first"]==list(range(32))
    assert c["target"]["outer_packed_indices"]==[]
    assert c["address"]["signal"]==addr and c["address"]["bits_lsb_first"]==list(range(6))
    assert c["address"]["outer_packed_indices"]==[]
    assert c["banks"]==[{"guard_level":level,"signal":owner+"."+bank,
        "declared_type":"logic[31:0][31:0]","outer_indices":list(range(32)),
        "inner_bits_lsb_first":list(range(32))} for level,bank in ((1,"mem_fp"),(0,"mem"))]
    assert c["bank_guard_bit"]==5 and c["lane_selector_bits_lsb_first"]==list(range(5))
    assert c["control_coordinates"]==[{"signal":addr,"bit":i,
        "role":"bank_guard" if i==5 else "lane_selector"} for i in range(6)]
    assert c["choices"]==[{"address_value":a,"guard_level":a//32,
        "source":owner+(".mem_fp" if a>=32 else ".mem"),"source_packed_indices":[a%32]} for a in range(64)]
    assert c["inner_mapping"]==[{"source_bit":i,"target_bit":i} for i in range(32)]
    assert c["potential_data_pairs"]==2048 and c["out_of_range_binary_address"] is False
    assert c["model_domain"]=="defined_binary_inputs_only"
    assert c["bank_values"]==c["permanent_constant"]=="not_inferred"
    assert all(c[k]=="not_proven" for k in ("address_reachability","writer_completeness","functional_influence","timing"))
    # Independent exhaustive address oracle on 66 independent bit patterns.
    # Reconstruct the selected value using the actual reported coordinates.
    for pattern in range(66):
        words=[((0x9e3779b9*(a+1))&0xffffffff) if pattern==64 else
               (0xffffffff^(0x9e3779b9*(a+1)&0xffffffff)) if pattern==65 else
               (1<<((pattern+a)%32)) if pattern<32 else
               (0xffffffff^(1<<((pattern+a)%32))) for a in range(64)]
        banks={owner+".mem":words[:32],owner+".mem_fp":words[32:]}
        for a in range(64):
            choice=[x for x in c["choices"] if x["address_value"]==a]
            assert len(choice)==1
            q=choice[0];value=banks[q["source"]][q["source_packed_indices"][0]]
            reconstructed=sum(((value>>p["source_bit"])&1)<<p["target_bit"] for p in c["inner_mapping"])
            assert reconstructed==words[a]

def reference_configuration(ast,rows):
    # The nearest enclosing instance body is common to the three roots.
    bodies=set()
    for row in rows:
        path=row["ast_path"].split("/")
        candidates=["/".join(path[:i+1]) for i,p in enumerate(path) if p=="body"]
        assert candidates
        bodies.add(candidates[-1])
    assert len(bodies)==1
    pointer=bodies.pop();body=at_pointer(ast,pointer)
    names={"ADDR_WIDTH":6,"DATA_WIDTH":32,"FPU":0,"ZFINX":0,
           "NUM_WORDS":32,"NUM_FP_WORDS":32,"NUM_TOT_WORDS":32}
    parameters=[m for m in body["members"] if m.get("kind")=="Parameter" and m.get("name") in names]
    assert len(parameters)==len(names)
    actual={m["name"]:integer_value(m.get("value")) for m in parameters}
    assert actual==names
    return {"body_ast_path":pointer,"parameters":actual,
            "bank_values":"not_inferred","address_reachability":"not_proven"}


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
        report=audit_packed_read_mux(ast,idx,graph)
        assert before=={k:file_sha(folder/k) for k in INPUTS}
        counts=report["counts"]
        assert report["historical_replay_exact"] and not report["historical_graph_promoted"] and not counts["truncated"] and report["new_historical_edges"]==0
        n=0 if name=="alu" else 3
        assert (counts["roots"],counts["supported"],counts["partial"],counts["choices"],
                counts["potential_data_pairs"],counts["control_coordinates"])==(n,n,0,64*n,2048*n,6*n),report["partial_reasons"]
        owner=TOP if name=="fixture" else "cv32e40p_core.id_stage_i.register_file_i"
        rows={r["candidate"]["target"]["signal"].rsplit(".",1)[1]:r for r in report["items"]}
        assert len(rows)==n and set(rows)==({f"rdata_{p}_o" for p in "abc"} if n else set())
        if n:
            for port in "abc":verify(rows[f"rdata_{port}_o"],owner,port)
        ids=[]
        if name!="fixture":
            expected=(479,254,225,477) if name=="alu" else (1199,531,668,2842)
            assert tuple(graph["bit_dependency_graph"]["counts"][k] for k in ("assignments","supported","partial","edges"))==expected
            ids=sorted(r["flat_assignment_id"] for r in report["items"])
            assert set(ids)==EXPECTED[name] and all(r["historical_residual"] for r in report["items"])
        configuration=reference_configuration(ast,report["items"]) if name=="core" else None
        detail=run/(name+".packed-read-mux.json");detail.write_text(json.dumps(report,indent=2),encoding="utf-8")
        summary["cases"].append({"name":name,"new_historical_residual_ids":ids,"counts":counts,
            "configuration":configuration,"historical_unchanged":True,"input_sha256":before,"detail_file":detail.name,"detail_sha256":file_sha(detail)})
        save()
    try:
        extract(run/"fixture",TOP,[FIXTURE]);case("fixture",run/"fixture")
        counts,_=simulate([FIXTURE],TOP,"rtlprep.sim_tests.packed_read_mux_pr137",run/"simulation")
        assert (counts["tests"],counts["passed"],counts["failed"],counts["skipped"])==(1,1,0,0)
        summary["simulation"]={"status":"passed","vectors":4224,"checks":12672}
        ref=Path(reference) if reference else Path(diagnostics(run/"reference"))
        d=json.loads(ref.read_text());assert d["status"]=="passed"
        case("alu",ref.parent/"alu");case("core",Path(d["core_reference_report"]).parent/"static")
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:3000];raise
    finally:
        save();print("PR137",summary["status"],"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--reference",type=Path)
    a=p.parse_args();execute(a.out,a.reference)
