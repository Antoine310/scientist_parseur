"""Real slang decision oracle, pinned CV32E40P scoreboard and priority mutant."""
import argparse
import json
from pathlib import Path
import tempfile
from xml.etree import ElementTree as ET
from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS,file_sha
from rtlprep.packed_nba_transition import audit_packed_nba
from scripts.cv32e40p_pr63 import REGFILE_WRAPPER,EXTRA_BLOBS,blob_bytes
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate
from scripts.rtl_fixtures import load_lock,verify_checkout

ROOT=Path(__file__).resolve().parents[1]
TOP="packed_nba_pr130"
FIXTURE=ROOT/"tests/fixtures/packed_nba_pr130.sv"
REAL_TOP="regfile_pr63"
REAL_SOURCE="rtl/cv32e40p_register_file_ff.sv"
CORE_OWNER="cv32e40p_core.id_stage_i.register_file_i"
ANCHOR="if (we_b_dec[i] == 1'b1) mem[i] <= wdata_b_i;"
MUTANT="if (we_b_dec[i] == 1'b1 && we_a_dec[i] == 1'b0) mem[i] <= wdata_b_i;"
COUNTEREXAMPLE="PR130_PRIORITY_MISMATCH expected=55667788 actual=11223344"

def oracle(report,owner,fixture=False):
    n=2 if fixture else 32
    assert report["counts"]=={"processes":n,"write_sites":2+3*(n-1),"truth_rows":2+8*(n-1)}
    assert report["observed_lanes"]==list(range(n)) and report["unobserved_lanes"]==[]
    assert report["target"]==owner+".mem"
    assert report["model_domain"]=="defined_binary_inputs_only"
    assert report["guaranteed_cycles"] is None and report["global_writer_completeness"]=="not_proven"
    assert report["historical_replay_exact"] and not report["historical_graph_promoted"] and report["new_historical_edges"]==0
    all_sites=[]
    for lane,item in enumerate(report["items"]):
        assert item["outer_index"]==lane and item["bits_lsb_first"]==list(range(32))
        assert item["target"]==owner+".mem" and item["event_steps"]==1 and item["guaranteed_cycles"] is None
        assert item["events"]==[{"signal":owner+".clk","edge":"PosEdge"},{"signal":owner+".rst_n","edge":"NegEdge"}]
        a,b=("en_a","en_b") if fixture else ("we_a_dec","we_b_dec")
        da,db=("a","b") if fixture else ("wdata_a_i","wdata_b_i")
        coords=[(x["signal"],x["bit"]) for x in item["guard_coordinates"]]
        expected={(owner+".rst_n",0)} if lane==0 else {(owner+".rst_n",0),(owner+"."+a,lane),(owner+"."+b,lane)}
        assert len(coords)==len(expected) and set(coords)==expected
        seen=set();sites={x["ast_path"]:x for x in item["write_sites"]}
        assert len(sites)==len(item["write_sites"])==(2 if lane==0 else 3)
        all_sites.extend(item["write_sites"])
        for row in item["truth_table"]:
            levels=tuple(row["levels"]);assert levels not in seen and all(type(v) is int and v in (0,1) for v in levels)
            seen.add(levels);values=dict(zip(coords,levels));rst=values[(owner+".rst_n",0)]
            ea=values.get((owner+"."+a,lane),0);eb=values.get((owner+"."+b,lane),0)
            act=row["action"];writes=row["ordered_writes"]
            if lane==0 or not rst:
                assert act["kind"]=="local_zero" and act["value"]==0
                assert len(writes)==1
            elif not(ea or eb):
                assert act=={"kind":"local_hold"} and writes==[]
            else:
                assert act["kind"]=="sampled_word" and act["source"]==owner+"."+(db if eb else da)
                assert act["bits_lsb_first"]==list(range(32))
                assert len(writes)==(2 if fixture and ea and eb else 1)
                if len(writes)==2:
                    assert sites[writes[0]]["source"]==owner+"."+da
            assert len(writes)==len(set(writes)) and all(w in sites for w in writes)
            assert row["overwritten_writes"]==writes[:-1]
            if writes: assert act==sites[writes[-1]]
        assert len(seen)==2**len(coords)
    assert len({s["ast_path"] for s in all_sites})==len(all_sites)
    if owner==CORE_OWNER:
        ids=[s["flat_assignment_id"] for s in all_sites]
        assert len(ids)==95 and set(ids)==set(range(946,1041)),ids
    return len(all_sites)

def execute(out,reference=None):
    out=out.resolve()
    entries=load_lock()
    for e in entries:
        root=(ROOT/e["destination"]).resolve()
        if out==root or out.is_relative_to(root): raise ValueError("output cannot be inside official RTL")
    entry=next(e for e in entries if e["repository"]=="openhwfoundation/cv32e40p")
    upstream=ROOT/entry["destination"];verify_checkout(upstream,entry)
    out.mkdir(parents=True,exist_ok=True);run=Path(tempfile.mkdtemp(prefix="run-",dir=out));path=run/"summary.json"
    summary={"status":"failed","cases":[],"scope":"event_local_binary_packed_words",
             "new_historical_residual_ids":[],"historical_graph_promoted":False,
             "rtl_equivalence":"not_performed","global_writer_completeness":"not_proven"}
    def save(): path.write_text(json.dumps(summary,indent=2),encoding="utf-8")
    def case(name,folder,owner,fixture=False):
        before={k:file_sha(folder/k) for k in INPUTS}
        ast=read_ast(folder/INPUTS[0]);idx=json.loads((folder/INPUTS[1]).read_text());graph=json.loads((folder/INPUTS[2]).read_text())
        result=audit_packed_nba(ast,idx,graph,owner,owner+".mem")
        detail=run/(name+".packed-nba.json");detail.write_text(json.dumps(result,indent=2),encoding="utf-8")
        oracle(result,owner,fixture)
        assert before=={k:file_sha(folder/k) for k in INPUTS}
        if owner==CORE_OWNER:
            assert tuple(graph["bit_dependency_graph"]["counts"][k] for k in ("assignments","supported","partial","edges"))==(1199,531,668,2842)
            for i in range(946,1041):
                row=graph["bit_dependency_graph"]["items"][i]
                assert row["target"]==owner+".mem" and row["coverage"]=="partial" and row["edge_count"]==0
        summary["cases"].append({"name":name,"counts":result["counts"],"detail_file":detail.name,
            "detail_sha256":file_sha(detail),"input_sha256":before,"historical_unchanged":True})
        save()
    try:
        extract(run/"fixture",TOP,[FIXTURE]);case("fixture",run/"fixture",TOP,True)
        counts,_=simulate([FIXTURE],TOP,"rtlprep.sim_tests.packed_nba_pr130",run/"fixture-sim")
        assert (counts["tests"],counts["passed"],counts["failed"],counts["skipped"])==(1,1,0,0)
        summary["fixture_simulation"]={"status":"passed","clocked_vectors":64,"checks":130}
        ref=Path(reference) if reference else Path(diagnostics(run/"reference"))
        d=json.loads(ref.read_text());assert d["status"]=="passed"
        core=Path(d["core_reference_report"]).parent
        case("core",core/"static",CORE_OWNER)
        official=core/"official_sources"/REAL_SOURCE
        assert blob_bytes(official.read_bytes())==EXTRA_BLOBS[REAL_SOURCE]
        source_sha=file_sha(official)
        wrapper=run/"regfile_pr63.sv";wrapper.write_text(REGFILE_WRAPPER,encoding="utf-8")
        sources=[official,wrapper]
        extract(run/"real",REAL_TOP,sources);case("real",run/"real",REAL_TOP+".rf")
        counts,xml=simulate(sources,REAL_TOP,"rtlprep.sim_tests.real_regfile_pr130",run/"gold")
        assert (counts["tests"],counts["passed"],counts["failed"],counts["skipped"])==(2,2,0,0)
        summary["real_simulation"]={"status":"passed","clocked_vectors":129,"checks":25643,
            "source_blob":EXTRA_BLOBS[REAL_SOURCE],"source_sha256":source_sha,"xml":str(xml)}
        save()
        # Single reviewed mutation, isolated copy. Compilation failure is not detection.
        text=official.read_text();assert text.count(ANCHOR)==1 and MUTANT not in text
        mutant_dir=run/"mutant-source";mutant_dir.mkdir()
        mutant=mutant_dir/official.name;mutant.write_text(text.replace(ANCHOR,MUTANT,1),encoding="utf-8")
        counts,xml=simulate([mutant,wrapper],REAL_TOP,"rtlprep.sim_tests.real_regfile_pr130",run/"mutant")
        assert (counts["tests"],counts["passed"],counts["failed"],counts["skipped"])==(2,1,1,0),counts
        failures=ET.parse(xml).findall(".//failure")
        assert len(failures)==1 and COUNTEREXAMPLE in (str(failures[0].attrib)+" "+(failures[0].text or ""))
        assert source_sha==file_sha(official) and blob_bytes(official.read_bytes())==EXTRA_BLOBS[REAL_SOURCE]
        verify_checkout(upstream,entry)
        summary["mutation"]={"status":"expected_mutation_failure","counterexample":COUNTEREXAMPLE,
             "mutant_sha256":file_sha(mutant),"unaffected_tests_passed":1}
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:3000];raise
    finally:
        save();print("PR130",summary["status"],"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--reference",type=Path)
    a=p.parse_args();execute(a.out,a.reference)
