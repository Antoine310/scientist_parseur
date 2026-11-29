"""Real Slang, independent exact coordinate oracles, RTL simulation, shared audit differential."""
import argparse
from contextlib import ExitStack
from unittest.mock import patch
import json
from pathlib import Path
import tempfile
from time import perf_counter
from rtlprep.analysis_budgets import read_ast
from rtlprep import capture_audit, shared_capture_preparation, localparam_range_concat_candidates, arithmetic_range_candidates
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.scalar_control_candidates import audit_scalar_control
from rtlprep.shared_capture_preparation import audit_compatible
from rtlprep.localparam_range_concat_candidates import audit_localparam_range_concat
from rtlprep.arithmetic_range_candidates import audit_arithmetic_range
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate
from scripts.rtl_fixtures import load_lock

ROOT=Path(__file__).resolve().parents[1]
TOP="scalar_control_pr128"
FIXTURE=ROOT/"tests/fixtures/scalar_control_pr128.sv"
REMAINING={
    "alu": {25,28,29,30,32,33,66,75,76,77,401},
    "core": {3,8,16,32,33,34,35,36,103,104,105,184,313,318,319,320,321,347,
             350,351,352,354,355,388,397,398,399,723,804,843,846,860,862,866,
             869,887,902,903,913,914,1041,1042,1043,1159},
}
TARGET={32,33,34,35,36,320,846,887}
L=lambda n: {"leaf":n}
def op(name,*args): return {"op":name,"args":list(args)}
def eq(width,a,b): return {**op("Equality",a,b),"width":width}
def coordinates(owner,spec):
    return {(owner+"."+n,b) for n,bs in spec for b in bs}
def bits(*names): return [(n,[0]) for n in names]

def verify_row(row,owner,target,bit,sources,tree,active,family):
    x=row["candidate"]
    assert row["instance"]==owner and row["context"]=="continuous",row
    assert x["family"]==row["family"]==family and x["target"]["signal"]==owner+"."+target,row
    assert x["target"]["bits_lsb_first"]==[bit] and x["target"]["outer_packed_indices"]==[],row
    assert x["tree"]==tree and x["runtime_branch_active"] is active,row
    assert x["model_domain"]=="defined_binary_inputs_only"
    expected={(s,b,owner+"."+target,bit) for s,b in coordinates(owner,sources)}
    def pairs(k):
        p=x[k]; result={(e["source"],e["source_bit"],e["target"],e["target_bit"]) for e in p}
        assert len(p)==len(result),p
        return result
    for key, wanted in (("pairs", expected if active else set()),
                        ("inactive_alternative_pairs", set() if active else expected)):
        actual = pairs(key)
        assert actual == wanted, (row["flat_assignment_id"], key,
                                   "missing", sorted(wanted - actual),
                                   "unexpected", sorted(actual - wanted))
    assert x["potential_pairs"]==(len(expected) if active else 0)
    assert x["local_values"]==([] if active else [{"target":owner+"."+target,"target_bit":bit,"value":0}])
    assert x["permanent_constant"]=="not_inferred" and x["functional_influence"]=="not_proven"
    assert x["guard_feasibility"]==x["priority"]==x["timing"]=="not_proven"

MUX_TREES=[L(0),op("LogicalAnd",L(0),op("LogicalNot",L(1))),L(0),
           op("LogicalAnd",L(0),op("LogicalNot",L(1))),L(0)]
FREG_TREE=op("LogicalOr",op("LogicalAnd",L(0),L(1)),op("LogicalAnd",L(2),L(3)))
TRIGGER_TREE=op("BinaryAnd",L(0),eq(32,L(1),L(2)))
STALL_TREE=op("BinaryAnd",L(0),op("BinaryOr",op("BinaryAnd",L(1),eq(1,L(2),{"constant":1})),L(3)))

def check_fixture(report):
    good=[r for r in report["items"] if "candidate" in r]
    keys={(r["instance"],r["candidate"]["target"]["signal"].rsplit(".",1)[1],
           r["candidate"]["target"]["bits_lsb_first"][0]):r for r in good}
    expected=set()
    for owner,active in ((TOP+".u_off",False),(TOP+".u_on",True)):
        for j,src in enumerate([bits("a"),bits("a","b"),bits("c"),bits("b","c"),bits("d")]):
            k=(owner,"events",j); expected.add(k)
            verify_row(keys[k],owner,"events",j,src,MUX_TREES[j],active,"parameter_scalar_mux")
        k=(owner,"fregs",0);expected.add(k)
        verify_row(keys[k],owner,"fregs",0,[("a",[0]),("bits_i",[0]),("b",[0]),("bits_i",[1])],
                   FREG_TREE,active,"parameter_scalar_mux")
    for target,sources,tree in (
        ("trigger_match",[("a",[0]),("pc",range(32)),("value_i",range(32))],TRIGGER_TREE),
        ("stall",[("b",[0]),("c",[0]),("bits_i",[1]),("d",[0])],STALL_TREE)):
        k=(TOP,target,0);expected.add(k)
        verify_row(keys[k],TOP,target,0,sources,tree,True,"logical_comparison")
    assert len(good)==len(keys)==len(expected) and set(keys)==expected
    assert report["counts"]["supported_by_family"]=={"parameter_scalar_mux":12,"logical_comparison":2}
    assert report["counts"]["potential_pairs"]==80
    assert report["counts"]["local_value_records"]==6
    assert report["counts"]["inactive_alternative_pairs"]==11

def check_corpus(name,report):
    good=[r for r in report["items"] if "candidate" in r and r["flat_assignment_id"] in REMAINING[name]]
    ids={r["flat_assignment_id"] for r in good}
    assert len(good)==len(ids) and ids==(TARGET if name=="core" else set()),(
        name, sorted(ids), [(r["flat_assignment_id"],r.get("reason")) for r in report["items"]
                            if r["flat_assignment_id"] in REMAINING[name]])
    if name=="alu": return sorted(ids)
    by_id={r["flat_assignment_id"]:r for r in good}
    csr="cv32e40p_core.cs_registers_i"
    for j,src in enumerate([bits("mhpmevent_pipe_stall_i"),bits("apu_typeconflict_i","apu_dep_i"),
                            bits("apu_contention_i"),bits("apu_dep_i","apu_contention_i"),bits("apu_wb_i")]):
        verify_row(by_id[32+j],csr,"hpm_events",11+j,src,MUX_TREES[j],False,"parameter_scalar_mux")
    verify_row(by_id[846],"cv32e40p_core","fregs_we",0,
        [("regfile_alu_we_fw",[0]),("regfile_alu_waddr_fw",[5]),("regfile_we_wb",[0]),
         ("regfile_waddr_fw_wb_o",[5])],FREG_TREE,False,"parameter_scalar_mux")
    verify_row(by_id[320],csr,"trigger_match_o",0,[("gen_trigger_regs.tmatch_control_exec_q",[0]),
        ("pc_id_i",range(32)),("gen_trigger_regs.tmatch_value_q",range(32))],TRIGGER_TREE,True,"logical_comparison")
    verify_row(by_id[887],"cv32e40p_core.id_stage_i","csr_apu_stall",0,[("csr_access",[0]),
        ("apu_en_ex_o",[0]),("apu_lat_ex_o",[1]),("apu_busy_i",[0])],STALL_TREE,True,"logical_comparison")
    assert all(r["historical_residual"] for r in good)
    return sorted(ids)

def execute(out,reference=None):
    out=out.resolve()
    for e in load_lock():
        root=(ROOT/e["destination"]).resolve()
        if out==root or out.is_relative_to(root):
            raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="run-",dir=out))
    summary={"status":"failed","cases":[],"model_domain":"defined_binary_inputs_only",
             "rtl_equivalence":"not_performed","historical_graph_promoted":False}
    path=run/"summary.json"
    def save(): path.write_text(json.dumps(summary,indent=2),encoding="utf-8")
    def case(name,folder):
        before={k:file_sha(folder/k) for k in INPUTS}
        ast=read_ast(folder/INPUTS[0]); idx=json.loads((folder/INPUTS[1]).read_text())
        graph=json.loads((folder/INPUTS[2]).read_text())
        def measure(fn):
            with ExitStack() as stack:
                mocks=[stack.enter_context(patch.object(module,"build_bit_access_index",
                            wraps=module.build_bit_access_index))
                       for module in (capture_audit,shared_capture_preparation,
                                      localparam_range_concat_candidates,arithmetic_range_candidates)]
                start=perf_counter()
                value=fn()
                elapsed=perf_counter()-start
                return value,elapsed,sum(m.call_count for m in mocks)
        independent,t_ind,n_ind=measure(lambda: {
            "pr123":audit_localparam_range_concat(ast,idx,graph),
            "pr125":audit_arithmetic_range(ast,idx,graph),
            "pr128":audit_scalar_control(ast,idx,graph)})
        shared,t_shared,n_shared=measure(lambda: audit_compatible(ast,idx,graph))
        assert (n_ind,n_shared)==(6,2),(n_ind,n_shared)
        assert independent==shared,"shared_audit_differential_disagreement"
        assert before=={k:file_sha(folder/k) for k in INPUTS}
        report=shared["pr128"]
        detail=run/(name+".scalar-control.json")
        detail.write_text(json.dumps(report,indent=2),encoding="utf-8")
        assert report["historical_replay_exact"] and report["new_historical_edges"]==0
        assert not report["historical_graph_promoted"] and not report["counts"]["truncated"]
        ids=[]
        if name=="fixture": check_fixture(report)
        else:
            expected=(479,254,225,477) if name=="alu" else (1199,531,668,2842)
            assert tuple(graph["bit_dependency_graph"]["counts"][k] for k in
                         ("assignments","supported","partial","edges"))==expected
            ids=check_corpus(name,report)
        summary["cases"].append({"name":name,"new_historical_residual_ids":ids,
            "counts":report["counts"],"partial_reasons":report["partial_reasons"],
            "shared_differential_exact":True,"historical_unchanged":True,
            "input_sha256":before,"detail_file":detail.name,"detail_sha256":file_sha(detail),
            "independent_seconds":t_ind,"shared_seconds":t_shared,
            "independent_bit_access_replays":n_ind,"shared_bit_access_replays":n_shared,
            "timing_scope":"single_pair_instrumented_observation"})
        save()
    try:
        extract(run/"fixture",TOP,[FIXTURE])
        case("fixture",run/"fixture")
        counts,_=simulate([FIXTURE],TOP,"rtlprep.sim_tests.scalar_control_pr128",run/"simulation")
        assert (counts["tests"],counts["passed"],counts["failed"],counts["skipped"])==(1,1,0,0)
        summary["simulation"]={"status":"passed","vectors":64*4*33,"checks":64*4*33*6}
        ref=Path(reference) if reference else Path(diagnostics(run/"reference"))
        d=json.loads(ref.read_text());assert d["status"]=="passed"
        case("alu",ref.parent/"alu")
        case("core",Path(d["core_reference_report"]).parent/"static")
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        save()
        print("PR128",summary["status"],"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--reference",type=Path)
    a=p.parse_args()
    execute(a.out,a.reference)
