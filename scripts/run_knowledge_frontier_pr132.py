"""Independent frozen endpoints on fresh PR131 snapshots, real CLI/MCP parity."""
import argparse
import asyncio
import json
from pathlib import Path
import sys
import tempfile

from rtlprep.census_query import INPUTS,file_sha
from rtlprep.knowledge_query import load_snapshot
from rtlprep.knowledge_frontier import load_bound_graph,query_frontier,MAX_RESPONSE_BYTES,_compact_bytes
from scripts.run_knowledge_pr131 import execute as knowledge_reference,cli
from scripts.run_packed_nba_pr130 import CORE_OWNER
from scripts.rtl_fixtures import load_lock

ROOT=Path(__file__).resolve().parents[1]


def select(i):
    return {"category":"selection_composition","assignment_id":i}


def nba(owner,lane):
    return {"category":"packed_nba","target":owner+".mem","outer_index":lane}


def oracle(name):
    """Labels derived from the reviewed RTL/PR131 archived graph, not the new query."""
    if name=="selection-fixture":
        owner="selection_composition_pr129"
        return [(select(0),"characterized_local_candidate","local_model_only",
                 {(owner+".data_i","conditional_data",tuple(range(32))),
                  (owner+".selector_i","selector",tuple(range(5))),
                  (owner+".gate_i","gate",(0,))},set()),
                (select(999),"unknown","assignment_not_observed_in_channel",set(),None),
                (nba(owner,0),"not_published","channel_not_published",set(),None)]
    if name=="nba-fixture":
        owner="packed_nba_pr130"
        return [(nba(owner,1),"characterized_local_candidate","local_model_only",None,set()),
                (nba(owner,0),"characterized_local_candidate","local_model_only",None,set()),
                (nba(owner,2),"unknown","outside_reported_lane_domain",set(),None),
                (select(0),"not_published","channel_not_published",set(),None)]
    owner="cv32e40p_core.ex_stage_i.alu_i"
    sel_hints={(owner+".operator_i",owner+".extract_is_signed","data"),
        ("cv32e40p_core.ex_stage_i.bmask_a_i",owner+".bmask_a_i","port_input"),
        (owner+".shift_left",owner+".shift_result","control"),
        (owner+".shift_left_result",owner+".shift_result","data"),
        (owner+".shift_right_result",owner+".shift_result","data")}
    rf=CORE_OWNER;parent="cv32e40p_core.id_stage_i"
    rf_hints={(parent+".rst_n",rf+".rst_n","port_input"),
        (rf+".waddr_a",rf+".we_a_dec","control"),(rf+".we_a_i",rf+".we_a_dec","data"),
        (rf+".waddr_b",rf+".we_b_dec","control"),(rf+".we_b_i",rf+".we_b_dec","data"),
        (parent+".regfile_wdata_wb_i",rf+".wdata_a_i","port_input"),
        (parent+".regfile_alu_wdata_fw_i",rf+".wdata_b_i","port_input")}
    return [(select(398),"characterized_local_candidate","local_model_only",
             {(owner+".shift_result","conditional_data",tuple(range(32))),
              (owner+".bmask_a_i","selector",tuple(range(5))),
              (owner+".extract_is_signed","gate",(0,))},sel_hints),
            (select(885),"refused","producer_refused",set(),None),
            (select(999999),"unknown","assignment_not_observed_in_channel",set(),None),
            (nba(rf,31),"characterized_local_candidate","local_model_only",None,rf_hints),
            (nba(rf,0),"characterized_local_candidate","local_model_only",None,{(parent+".rst_n",rf+".rst_n","port_input")}),
            (nba(rf+".unknown",0),"unknown","outside_explicit_packed_target",set(),None)]


def check_nba(root,name,lane):
    f=root["frontiers"];p=root["record"]["payload"]
    roles=[x["role"] for x in f]
    assert roles.count("event")==2 and roles.count("local_zero")==1
    assert all(not x["exploration_eligible"] for x in f if x["role"] in ("event","previous_word","local_zero"))
    zero=next(x for x in f if x["role"]=="local_zero")
    assert zero["value"]==0 and zero["outer_packed_indices"]==[lane]
    if lane==0:
        assert len(f)==4 and roles.count("guard")==1
        assert zero["valuation_indices"]==[0,1] and "previous_word" not in roles and "sampled_word" not in roles
    else:
        assert len(f)==9 and roles.count("guard")==3 and roles.count("sampled_word")==2
        hold=next(x for x in f if x["role"]=="previous_word")
        assert hold["outer_packed_indices"]==[lane] and hold["signal"]==p["target"]
        coords=[(c["signal"],c["bit"]) for c in p["guard_coordinates"]]
        owner=p["target"].rsplit(".",1)[0]
        a,b=("en_a","en_b") if name=="nba-fixture" else ("we_a_dec","we_b_dec")
        da,db=("a","b") if name=="nba-fixture" else ("wdata_a_i","wdata_b_i")
        expected={"zero":set(),"hold":set(),owner+"."+da:set(),owner+"."+db:set()}
        for i,row in enumerate(p["truth_table"]):
            vals=dict(zip(coords,row["levels"]))
            rst=vals[owner+".rst_n",0];ea=vals[owner+"."+a,lane];eb=vals[owner+"."+b,lane]
            expected["zero" if not rst else owner+"."+db if eb else owner+"."+da if ea else "hold"].add(i)
        assert set(zero["valuation_indices"])==expected["zero"]
        assert set(hold["valuation_indices"])==expected["hold"]
        for x in f:
            if x["role"]=="sampled_word":
                assert set(x["valuation_indices"])==expected[x["signal"]] and x["bits_lsb_first"]==list(range(32))


async def probe(name,sp,folder,output):
    from mcp import Client,StdioServerParameters
    s=load_snapshot(sp);gp=folder/INPUTS[2];graph,h=load_bound_graph(gp,s)
    paths=[sp,*(folder/k for k in INPUTS)];before=[file_sha(p) for p in paths]
    params=StdioServerParameters(command=sys.executable,args=["-m","rtlprep","mcp","--knowledge",str(sp),
            "--index",str(folder/INPUTS[1]),"--graph",str(gp)])
    queries=[];sizes=[]
    async with Client(params) as client:
        tools=await client.list_tools();names={t.name for t in tools.tools}
        assert len(names)==20 and {"rtl_knowledge","rtl_knowledge_frontier"}<=names
        tool=next(t for t in tools.tools if t.name=="rtl_knowledge_frontier")
        schema=getattr(tool,"input_schema",None) or getattr(tool,"inputSchema",None)
        assert set(schema["properties"])=={"mode","category","assignment_id","target","outer_index","limit","offset"}
        async def page(**kwargs):
            resp=await client.call_tool("rtl_knowledge_frontier",kwargs)
            assert not resp.is_error,(kwargs,resp)
            result=resp.structured_content
            argv=["knowledge-frontier",sp,"--graph",gp]
            for k,v in kwargs.items(): argv.extend(["--"+k.replace("_","-"),v])
            assert result==cli(*argv)==query_frontier(s,graph=graph,graph_sha256=h,**kwargs)
            sizes.append(len(_compact_bytes(result)))
            queries.append({"query":kwargs,"response":result})
            return result
        for root,status,reason,coords,expected in oracle(name):
            strict=await page(mode="strict",**root)
            assert (strict["root_status"],strict["stop_reason"])==(status,reason)
            assert strict["structural_hints"]["status"]=="disabled_in_strict_mode" and strict["structural_hints"]["total"] is None
            assert strict["typed_composition"]==strict["transitive_traversal"]=="not_performed"
            if coords is not None:
                assert {(p["signal"],p["role"],tuple(p["bits_lsb_first"])) for p in strict["frontiers"]}==coords
            else:
                check_nba(strict,name,root["outer_index"])
            offset=0;observed=[]
            while True:
                exp=await page(mode="exploratory",limit=2,offset=offset,**root)
                assert exp["root_status"]==status and exp["record"]==strict["record"] and exp["frontiers"]==strict["frontiers"]
                hints=exp["structural_hints"]
                assert hints["total"]==(None if expected is None else len(expected))
                observed.extend(hints["items"])
                if hints["next_offset"] is None: break
                offset=hints["next_offset"]
            if expected is None: assert observed==[]
            else:
                assert {(x["edge"]["source"],x["edge"]["target"],x["edge"]["kind"]) for x in observed}==expected
                assert len(observed)==len(expected)
                assert all(x["edge"]==graph["edges"][x["historical_edge_ordinal"]]
                           and x["coordinate_mapping"] is None and x["guaranteed_cycles"] is None
                           and x["status"]=="structural_hint_only" for x in observed)
        for bad in ({"mode":"auto",**select(0)},{"mode":"strict","category":"selection_composition"},
                    {"mode":"strict","category":"packed_nba","target":"mem","outer_index":32},
                    {"mode":"exploratory","limit":101,**select(0)}):
            resp=await client.call_tool("rtl_knowledge_frontier",bad);assert resp.is_error,bad
    # Snapshot-only server has no graph path to explore, even if an agent requests it.
    params=StdioServerParameters(command=sys.executable,args=["-m","rtlprep","mcp","--knowledge",str(sp)])
    root=oracle(name)[0][0]
    async with Client(params) as client:
        resp=await client.call_tool("rtl_knowledge_frontier",{"mode":"exploratory",**root})
        assert not resp.is_error
        result=resp.structured_content
        assert result==cli("knowledge-frontier",sp,"--mode","exploratory","--category",root["category"],
            *(["--assignment-id",root["assignment_id"]] if "assignment_id" in root else
              ["--target",root["target"],"--outer-index",root["outer_index"]]))
        assert result["structural_hints"]["status"]=="graph_not_configured"
        queries.append({"query":{"mode":"exploratory",**root},"response":result,"graph_configured":False})
        sizes.append(len(_compact_bytes(result)))
    assert before==[file_sha(p) for p in paths] and max(sizes)<=MAX_RESPONSE_BYTES
    output.write_text(json.dumps(queries,indent=2),encoding="utf-8")
    return {"name":name,"queries":len(queries),"max_response_compact_bytes":max(sizes),
            "detail_file":output.name,"detail_sha256":file_sha(output),"snapshot_sha256":before[0],
            "input_sha256":dict(zip(INPUTS,before[1:])),
            "cli_api_mcp_exact":True,"independent_oracle_exact":True,"input_unchanged":True}


def execute(out,reference=None,selection=None,nba_ref=None,knowledge=None):
    out=out.resolve()
    for e in load_lock():
        root=(ROOT/e["destination"]).resolve()
        if out==root or out.is_relative_to(root): raise ValueError("output inside official RTL")
    out.mkdir(parents=True,exist_ok=True);run=Path(tempfile.mkdtemp(prefix="run-",dir=out))
    path=run/"summary.json";summary={"status":"failed","cases":[],"functional_influence":"not_proven",
        "design_coverage":"not_measured","historical_graph_promoted":False}
    def save(): path.write_text(json.dumps(summary,indent=2),encoding="utf-8")
    try:
        # In standalone mode PR131 builds its own nested references; in CI reuse
        # exact fresh reports from the same workflow. No upstream writes.
        kr=Path(knowledge) if knowledge else Path(knowledge_reference(run/"knowledge"))
        kd=json.loads(kr.read_text());assert kd["status"]=="passed"
        if knowledge:
            assert reference and selection and nba_ref
            ref,sr,nr=map(Path,(reference,selection,nba_ref))
        else:
            assert not any((reference,selection,nba_ref))
            ref=next(kr.parent.glob("reference/run-*/diagnostics.result.json"))
            sr=next(kr.parent.glob("selection/run-*/summary.json"))
            nr=next(kr.parent.glob("nba/run-*/summary.json"))
        d=json.loads(ref.read_text());assert d["status"]=="passed"
        folders={"selection-fixture":sr.parent/"fixture","nba-fixture":nr.parent/"fixture",
                 "core":Path(d["core_reference_report"]).parent/"static"}
        for row in kd["cases"]:
            name=row["name"];sp=kr.parent/row["snapshot"]
            assert file_sha(sp)==row["sha256"]
            result=asyncio.run(asyncio.wait_for(probe(name,sp,folders[name],run/(name+".frontiers.json")),timeout=240))
            summary["cases"].append(result);save()
        assert {x["name"] for x in summary["cases"]}==set(folders)
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:3000];raise
    finally:
        save();print("PR132",summary["status"],"summary:",path)
    return path


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    for name in ("reference","selection","nba","knowledge"): p.add_argument("--"+name,type=Path)
    a=p.parse_args();execute(a.out,a.reference,a.selection,a.nba,a.knowledge)
