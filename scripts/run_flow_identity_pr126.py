"""Real AST, independent graph/flow oracle, simulation and pinned core census."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import tempfile
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate

TOP="flow_identity_pr126"
FIXTURE=Path(__file__).resolve().parents[1]/"tests/fixtures/flow_identity_pr126.sv"
def read(path):
    return json.loads(path.read_text())

def reconcile(graph, expected_processes):
    f=graph["register_flow"]; q=graph["sequential_candidates"]; t=graph["intercycle_dependencies"]
    c=f["counts"]; inventory=f["process_inventory"]
    assert c["always_ff_seen"]==len(inventory)==expected_processes
    assert sum(p["nonwhole_target_assignments"] for p in inventory)==c["nonwhole_target_assignments"]
    assert sum(p["unresolved_target_assignments"] for p in inventory)==c["unresolved_target_assignments"]
    assert len({p["process"] for p in inventory})==expected_processes
    assert c["always_ff_seen"]==c["complete_processes"]+c["partial_processes"]+c["processes_without_writes"]
    assert Counter(p["status"] for p in inventory)==Counter({
        "complete":c["complete_processes"],"partial":c["partial_processes"],
        "no_explicit_writes_in_supported_process":c["processes_without_writes"]})
    assert not c["truncated"]
    for report in (q,t):
        assert report["identity_policy"]==f["identity_policy"]=="exact_semantic_address"
        for k in ("nonwhole_target_assignments","unresolved_target_assignments","processes_without_resolved_target",
                  "processes_without_writes","probe_truncated_processes"):
            assert report["counts"][k]==c[k]
        assert {(r["target"],r["process"]) for r in report["items"]}=={(r["target"],r["process"]) for r in f["items"]}
    for p in inventory:
        rows=[r for r in f["items"] if r["process"]==p["process"]]
        assert sorted(r["target"] for r in rows)==p["target_bases"]
        if p["status"]=="partial":
            assert all(r["coverage"]=="partial" and r["paths"]==[] for r in rows)
    return {"flow":c,"sequential":q["counts"],"intercycle":t["counts"],
            "process_inventory":inventory}

def fixture_oracle(graph):
    result=reconcile(graph,4)
    f={r["target"]:r for r in graph["register_flow"]["items"]}
    t={r["target"]:r for r in graph["intercycle_dependencies"]["items"]}
    assert set(f)=={TOP+"."+n for n in ("q_outer","q_inner","g.q","bit_q","range_q")}
    edges={(e["source"],e["target"],e["kind"]) for e in graph["edges"]}
    for dest,scope in (("q_outer",""),("q_inner","g."),("g.q","g.")):
        target=TOP+"."+dest
        src,en,clk=[TOP+"."+scope+n for n in ("src","en","tick")]
        opposite="" if scope else "g."
        row=f[target]; inter=t[target]
        assert row["coverage"]=="syntactic_paths_supported"
        assert row["events"]==[{"edge":"PosEdge","signal":clk}]
        assert row["paths"][0]["last_nonblocking_write"]["rhs"]=={"kind":"signal","path":src}
        assert row["paths"][0]["guards"][0]["condition"]=={"kind":"signal","path":en}
        assert inter["coverage"]=="syntactic_event_candidates_supported"
        assert inter["paths"][0]["data_sources"]==[src]
        assert inter["paths"][0]["control_sources"]==[en]
        assert inter["paths"][1]["relation"]=="local_hold_candidate"
        for signal,kind in ((src,"data"),(en,"control"),(clk,"event")):
            assert (signal,target,kind) in edges,(signal,target,kind)
        for name,kind in (("src","data"),("en","control"),("tick","event")):
            assert (TOP+"."+opposite+name,target,kind) not in edges
    for n in ("bit_q","range_q"):
        assert f[TOP+"."+n]["coverage"]==t[TOP+"."+n]["coverage"]=="partial"
        assert f[TOP+"."+n]["paths"]==t[TOP+"."+n]["paths"]==[]
    for src,dst in (("data_i","bit_q"),("inner_src","range_q"),("outer_src","range_q")):
        assert (TOP+"."+src,TOP+"."+dst,"data") in edges
        assert (TOP+".clk",TOP+"."+dst,"event") in edges
    assert result["flow"]["nonwhole_target_assignments"]==2
    assert result["flow"]["unresolved_target_assignments"]==0
    return result

def execute(out,reference=None):
    out=out.resolve(); out.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="run-",dir=out))
    summary={"status":"failed","scope":"identity_and_explicit_flow_omissions",
             "rtl_equivalence":"not_performed","functional_influence":"not_proven"}
    try:
        graph,_=extract(run/"fixture",TOP,[FIXTURE])
        summary["fixture"]=fixture_oracle(graph)
        counts,_=simulate([FIXTURE],TOP,"rtlprep.sim_tests.flow_identity_pr126",run/"simulation")
        assert (counts["tests"],counts["passed"],counts["failed"],counts["skipped"])==(1,1,0,0)
        summary["simulation"]={"status":"passed","vectors":128,"word_checks":640,
                               "source_sha256":hashlib.sha256(FIXTURE.read_bytes()).hexdigest()}
        if reference is None:
            d=read(diagnostics(run/"reference"))
        else:
            d=read(reference)
        assert d["status"]=="passed"
        for name,folder,n,bit in (
            ("alu",Path(d["core_reference_report"]).parent.parent.parent/"alu",1,(479,254,225,477)),
            ("core",Path(d["core_reference_report"]).parent/"static",60,(1199,531,668,2842))):
            # Core report path is inside reference/run-*/core/run-*/.
            g=read(folder/"rtl_dependencies.json")
            c=g["bit_dependency_graph"]["counts"]
            assert tuple(c[k] for k in ("assignments","supported","partial","edges"))==bit
            summary[name]=reconcile(g,n)
            assert (len(g["nodes"]),len(g["edges"]),len(g["warnings"]))==((149,328,3) if name=="alu" else (1597,3566,15))
            if name=="core":
                assert summary[name]["flow"]["nonwhole_target_assignments"]==121
                assert sum(p["assignment_occurrences"] for p in summary[name]["process_inventory"])==429
                prior={f"cv32e40p_core.id_stage_i.register_file_i#ff{i}" for i in range(8,40)} | {
                      f"cv32e40p_core.cs_registers_i#ff{i}" for i in range(53,61)}
                old_missing=[p for p in summary[name]["process_inventory"] if p["process"] in prior]
                actual={p["process"] for p in old_missing}
                assert len(old_missing)==len(prior)==40 and actual==prior, {
                    "missing": sorted(prior-actual), "unexpected": sorted(actual-prior)}
                assert sum(p["assignment_occurrences"] for p in old_missing)==122, old_missing
                assert all(p["status"] in ("complete","partial") for p in old_missing)
                summary[name]["historically_unclassified_processes"]=old_missing
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"
        raise
    finally:
        (run/"summary.json").write_text(json.dumps(summary,indent=2))
        print("Summary:",run/"summary.json")
    return summary

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--reference",type=Path)
    a=p.parse_args()
    print(json.dumps(execute(a.out,a.reference),indent=2))
