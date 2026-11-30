"""Fresh producer artifacts, independent expectations, real CLI and MCP parity."""
import argparse
import asyncio
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from rtlprep.knowledge_query import (CHANNELS,MAX_RESPONSE_BYTES,load_snapshot,query_knowledge,
                                     _compact_bytes)
from rtlprep.census_query import INPUTS,file_sha
from scripts.run_selection_composition_pr129 import execute as selection_reference
from scripts.run_packed_nba_pr130 import execute as nba_reference,CORE_OWNER
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.rtl_fixtures import load_lock

ROOT=Path(__file__).resolve().parents[1]

def cli(*args):
    proc=subprocess.run([sys.executable,"-m","rtlprep",*map(str,args)],cwd=ROOT,
                        capture_output=True,text=True,timeout=180)
    assert proc.returncode==0,(proc.returncode,proc.stderr[-3000:])
    return json.loads(proc.stdout)


def query_cli(snapshot,kwargs):
    args=["knowledge",snapshot]
    for k,v in kwargs.items(): args.extend(["--"+k.replace("_","-"),v])
    return cli(*args)


def detail(summary,name):
    summary=Path(summary)
    d=json.loads(summary.read_text())
    assert d["status"]=="passed"
    row=next(r for r in d["cases"] if r["name"]==name)
    p=summary.parent/row["detail_file"]
    assert file_sha(p)==row["detail_sha256"]
    return json.loads(p.read_text()),row["input_sha256"]


async def probe(snapshot_path,folder,expected,core=False):
    from mcp import Client,StdioServerParameters
    s=load_snapshot(snapshot_path)
    paths=[snapshot_path,*(folder/k for k in INPUTS)]
    before=[file_sha(p) for p in paths]
    params=StdioServerParameters(command=sys.executable,args=["-m","rtlprep","mcp","--knowledge",str(snapshot_path),
        "--index",str(folder/INPUTS[1]),"--graph",str(folder/INPUTS[2])])
    pages=0;sizes=[]
    async with Client(params) as client:
        tools=await client.list_tools();names={t.name for t in tools.tools}
        assert len(names)==20 and {"rtl_knowledge","rtl_knowledge_frontier"}<=names
        tool=next(t for t in tools.tools if t.name=="rtl_knowledge")
        schema=getattr(tool,"input_schema",None) or getattr(tool,"inputSchema",None)
        assert isinstance(schema,dict) and set(schema["properties"])=={"category","target","status","assignment_id","outer_index","limit","offset"}
        async def call(name,kwargs):
            res=await client.call_tool(name,kwargs)
            assert not res.is_error,(name,res)
            return res.structured_content
        caps=await call("rtl_capabilities",{})
        assert caps["knowledge_available"] and caps["knowledge_bound_artifacts"]==["rtl_index.json","rtl_dependencies.json"]
        assert not caps["runs_eda"] and not caps["edits_files"]
        async def page(kwargs):
            nonlocal pages
            actual=await call("rtl_knowledge",kwargs)
            assert actual==query_knowledge(s,**kwargs)==query_cli(snapshot_path,kwargs)
            sizes.append(len(_compact_bytes(actual)));pages+=1
            return actual
        for category in CHANNELS:
            offset=0;observed=[]
            while True:
                p=await page({"category":category,"limit":5,"offset":offset})
                assert p["channel_status"]==("published" if category in expected else "not_published")
                assert p["total"]==expected.get(category)
                observed.extend(x["record_id"] for x in p["items"])
                if p["next_offset"] is None: break
                offset=p["next_offset"]
            assert len(observed)==len(set(observed))==(expected.get(category) or 0)
        if core:
            p=await page({"category":"selection_composition","assignment_id":398})
            assert p["total"]==1 and p["items"][0]["payload"]["candidate"]["potential_pairs"]==38
            p=await page({"category":"selection_composition","status":"refused"})
            assert p["total"]==6 and all(x["target"] is None for x in p["items"])
            p=await page({"category":"packed_nba","target":CORE_OWNER+".mem","outer_index":31})
            assert p["total"]==1 and len(p["items"][0]["payload"]["truth_table"])==8
            p=await page({"category":"packed_nba","target":"mem"})
            assert p["total"]==0 and p["channel_status"]=="published"
        for bad in ({"category":"other"},{"category":"packed_nba","limit":101},
                    {"category":"selection_composition","outer_index":1},{"category":"packed_nba","offset":-1}):
            res=await client.call_tool("rtl_knowledge",bad);assert res.is_error,bad
    assert before==[file_sha(p) for p in paths] and max(sizes)<=MAX_RESPONSE_BYTES
    return {"pages":pages,"max_response_compact_bytes":max(sizes),"records":expected,
            "protocol":"real_sdk_stdio","cli_api_mcp_exact":True,"input_unchanged":True}


def execute(out,reference=None,selection=None,nba=None):
    out=out.resolve()
    for entry in load_lock():
        upstream=(ROOT/entry["destination"]).resolve()
        if out==upstream or out.is_relative_to(upstream): raise ValueError("output inside official RTL")
    out.mkdir(parents=True,exist_ok=True);run=Path(tempfile.mkdtemp(prefix="run-",dir=out))
    path=run/"summary.json";summary={"status":"failed","cases":[],"functional_influence":"not_proven",
          "design_coverage":"not_measured","historical_graph_promoted":False}
    def save(): path.write_text(json.dumps(summary,indent=2),encoding="utf-8")
    try:
        ref=Path(reference) if reference else Path(diagnostics(run/"reference"))
        sr=Path(selection) if selection else Path(selection_reference(run/"selection",reference=ref))
        nr=Path(nba) if nba else Path(nba_reference(run/"nba",reference=ref))
        d=json.loads(ref.read_text());assert d["status"]=="passed"
        core=Path(d["core_reference_report"]).parent/"static"
        cases=[("selection-fixture",sr.parent/"fixture",None,{"selection_composition":6},
                {"selection_composition":detail(sr,"fixture")}),
               ("nba-fixture",nr.parent/"fixture","packed_nba_pr130",{"packed_nba":2},
                {"packed_nba":detail(nr,"fixture")}),
               ("core",core,CORE_OWNER,{"selection_composition":10,"packed_nba":32},
                {"selection_composition":detail(sr,"core"),"packed_nba":detail(nr,"core")})]
        for name,folder,owner,counts,references in cases:
            p=run/(name+".knowledge.json")
            argv=["knowledge-build",folder,"--out",p]
            if "selection_composition" not in counts: argv.append("--no-selection")
            if owner: argv.extend(["--packed-owner",owner,"--packed-target",owner+".mem"])
            built=cli(*argv);assert built["status"]=="passed"
            s=load_snapshot(p)
            for category,(report,hashes) in references.items():
                assert s["channels"][category]["report"]==report and s["input_sha256"]==hashes,(name,category)
            row=asyncio.run(asyncio.wait_for(probe(p,folder,counts,name=="core"),timeout=180))
            summary["cases"].append({"name":name,"snapshot":p.name,"sha256":file_sha(p),
                                      "producer_reports_exact":True,**row})
            save()
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:3000];raise
    finally:
        save();print("PR131",summary["status"],"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    for name in ("reference","selection","nba"): p.add_argument("--"+name,type=Path)
    a=p.parse_args();execute(a.out,a.reference,a.selection,a.nba)
