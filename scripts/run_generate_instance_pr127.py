"""Validate qualified named generate paths on real Slang and RTL simulation."""
import argparse
import json
from pathlib import Path
import tempfile
from collections import Counter
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate
from rtlprep.hierarchy import trace_hierarchical
from rtlprep.aggregate_layout import assignment_sites
from rtlprep.capture_audit import inventory, Budget
from rtlprep.analysis import summarize_ast
from rtlprep.mcp_data import ReadOnlyRtl

TOP="generate_instance_pr127"
FIXTURE=Path(__file__).resolve().parents[1]/"tests/fixtures/generate_instance_pr127.sv"


def read(p):
    return json.loads(p.read_text())


def check_fixture(folder,g,idx):
    expected=[TOP,TOP+".g1.u_reg",TOP+".g2.inner.u_reg"]
    assert [x["path"] for x in idx["instances"]]==expected
    assert [x["parent"] for x in idx["instances"]]==[None,TOP,TOP]
    assert idx["instances"][1]["generate_scopes"]==["g1"]
    assert idx["instances"][2]["generate_scopes"]==["g2","inner"]
    ast=read(folder/"elaborated_ast.json")
    assert [x["hierarchy_path"] for x in summarize_ast(ast)["instances"]]==expected
    census=inventory(ast,set(expected),Budget())
    sites=list(assignment_sites(ast))
    assert Counter(x[2] for x in census)==Counter(x[0] for x in sites)
    assert {id(x[0]) for x in census}=={id(x[2]) for x in sites}
    assert Counter(x[2] for x in census)==Counter({TOP:2,expected[1]:3,expected[2]:3})
    edges={(x["source"],x["target"],x["kind"]) for x in g["edges"]}
    bit_edges={(x["source"],x["source_bit"],x["target"],x["target_bit"]) for x in g["bit_dependency_graph"]["edges"]}
    required=set(); forbidden=set(); traces=[]
    api=ReadOnlyRtl(index_file=folder/"rtl_index.json",graph_file=folder/"rtl_dependencies.json")
    for path,scope,input_name,output_name,clock,other in (
        (expected[1],TOP+".g1","a","qa","clk_a",expected[2]),
        (expected[2],TOP+".g2.inner","b","qb","clk_b",expected[1])):
        q,d,clk=path+".q",path+".d",path+".clk"
        required.update({(TOP+"."+input_name,scope+".src","data"),(scope+".src",d,"port_input"),
                         (TOP+"."+clock,clk,"port_input"),(d,q,"data"),(clk,q,"event"),
                         (q,TOP+"."+output_name,"port_output")})
        forbidden.update({(other+".d",q,"data"),(other+".clk",q,"event"),
                          (other+".q",TOP+"."+output_name,"port_output")})
        # q <= d is outside the historical selection gate; do not invent a row.
        assert not any(r["target"]==q for r in g["bit_accesses"]["items"])
        assert not any(e[2]==q for e in bit_edges)
        assert (path+".bits",0,path+".bit_copy",0) in bit_edges
        assert (other+".bits",0,path+".bit_copy",0) not in bit_edges
        assert len([r for r in g["bit_accesses"]["items"] if r["target"]==path+".bit_copy"])==1
        for key in ("expressions","register_flow","sequential_candidates","intercycle_dependencies"):
            rows=[r for r in g[key]["items"] if r["target"]==q]
            assert len(rows)==1,(key,q,rows)
        row=next(r for r in g["intercycle_dependencies"]["items"] if r["target"]==q)
        assert row["coverage"]=="syntactic_event_candidates_supported"
        assert row["paths"][0]["data_sources"]==[d]
        assert row["events"]==[{"edge":"PosEdge","signal":clk}]
        trace=trace_hierarchical(g,TOP+"."+output_name)
        assert not trace["truncated"]
        assert len(trace["paths"])==1,trace
        p=trace["paths"][0]
        assert p["boundary"]==TOP+"."+input_name and p["event_steps"]==1,p
        assert [e["event_identity_candidate"] for e in p["chain"] if "local_event" in e]==[
            {"edge":"PosEdge","signal":TOP+"."+clock}]
        traces.append(p)
        assert api.instance(path)["parent"]==TOP
        assert api.register_flow(q)["items"][0]["target"]==q
    assert required<=edges,sorted(required-edges)
    assert not forbidden&edges,sorted(forbidden&edges)
    assert not any(".inactive." in n or n.startswith(TOP+".u_reg.") for n in g["nodes"])
    assert idx["source_fingerprint"]==g["source_fingerprint"]
    assert idx["transitive_includes_verified"] is g["transitive_includes_verified"] is False
    return {"instances":expected,"required_edges":sorted(required),"forbidden_edges":sorted(forbidden),
            "assignment_occurrences":len(census),"traces":traces,
            "graph_counts":g["counts"],"bit_counts":g["bit_dependency_graph"]["counts"]}


def execute(out,reference=None):
    out=out.resolve();out.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="run-",dir=out))
    summary={"status":"failed","scope":"named_active_generate_instances_only",
             "formal_proof":"not_performed","guaranteed_cycles":None,
             "transitive_includes_verified":False}
    try:
        graph,idx=extract(run/"fixture",TOP,[FIXTURE])
        summary["fixture"]=check_fixture(run/"fixture",graph,idx)
        counts,_=simulate([FIXTURE],TOP,"rtlprep.sim_tests.generate_instance_pr127",run/"simulation")
        assert (counts["tests"],counts["passed"],counts["failed"],counts["skipped"])==(1,1,0,0)
        summary["simulation"]={"status":"passed","vectors":64,"word_checks":128}
        d=read(reference if reference is not None else diagnostics(run/"reference"))
        assert d["status"]=="passed"
        core=Path(d["core_reference_report"]).parent
        for name,folder,instances,signal,bit in (
            ("alu",core.parent.parent/"alu",4,(149,328,3),(479,254,225,477)),
            ("core",core/"static",24,(1597,3566,15),(1199,531,668,2842))):
            g=read(folder/"rtl_dependencies.json")
            a=read(folder/"elaborated_ast.json")
            i=summarize_ast(a)
            assert i["instance_count"]==instances
            assert (len(g["nodes"]),len(g["edges"]),len(g["warnings"]))==signal
            assert tuple(g["bit_dependency_graph"]["counts"][k] for k in ("assignments","supported","partial","edges"))==bit
            f=g["register_flow"]["counts"]
            assert (f["always_ff_seen"],f["complete_processes"],f["partial_processes"],f["captured"])==(
                (1,1,0,8) if name=="alu" else (60,13,47,176))
            summary[name]={"instances":instances,"graph_counts":g["counts"],
                           "bit_counts":g["bit_dependency_graph"]["counts"],"flow_counts":f}
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"
        raise
    finally:
        (run/"summary.json").write_text(json.dumps(summary,indent=2))
        print("PR127",summary["status"],"summary:",run/"summary.json")
    return summary


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--reference",type=Path)
    a=p.parse_args()
    execute(a.out,a.reference)
