"""PR131: versioned read-only views of two audited binary candidate channels.

Offline build replays Python audits on operator-selected artifacts. Querying a
snapshot neither reruns those audits nor authenticates the recorded evidence.
"""
from collections import Counter
from copy import deepcopy
import hashlib
from itertools import product
import json
import os
from pathlib import Path
import re
import tempfile

from .analysis_budgets import DEFAULT_BUDGET, read_ast
from .census_query import (INPUTS, MAX_INDEX_BYTES, MAX_GRAPH_BYTES, file_sha,
                           _load, _compact_bytes)
from .selection_composition_candidates import audit_selection_composition
from .packed_nba_transition import audit_packed_nba

SCHEMA = "rtlprep_local_knowledge"
CHANNELS = ("selection_composition", "packed_nba")
MAX_SNAPSHOT_BYTES = 16 * 1024 * 1024
MAX_RESPONSE_BYTES = 256 * 1024
MAX_PAGE = 100
FAMILIES = {"gated_dynamic_bit", "package_enum_bit", "fixed_packed_word"}
LIMITS = {"functional_influence":"not_proven", "design_coverage":"not_measured",
          "historical_graph_promoted":False, "new_historical_edges":0,
          "rtl_equivalence":"not_performed", "global_writer_completeness":"not_proven",
          "guaranteed_cycles":None, "model_domain":"defined_binary_inputs_only"}


def require(ok, reason):
    if not ok:
        raise ValueError("knowledge: " + reason)


def string(v, cap=4096):
    return isinstance(v, str) and 0 < len(v) <= cap


def nat(v, cap=2**31-1):
    return type(v) is int and 0 <= v <= cap


def digest(value):
    return hashlib.sha256(_compact_bytes(value)).hexdigest()


def sha(v):
    return isinstance(v,str) and re.fullmatch(r"[0-9a-f]{64}",v) is not None


def pointer(v):
    return string(v) and v.startswith("/design/members/")


def source_location(v):
    return (isinstance(v,dict) and set(v)=={"file","line"}
            and (v["file"] is None or string(v["file"]))
            and (v["line"] is None or nat(v["line"])))


def claims(report):
    require(type(report.get("schema_version")) is int and report["schema_version"]==1
            and report.get("historical_replay_exact") is True
            and report.get("historical_graph_promoted") is False
            and type(report.get("new_historical_edges")) is int and report["new_historical_edges"]==0
            and report.get("functional_influence")=="not_proven"
            and report.get("design_coverage")=="not_measured","invalid producer claims")


def selection_records(report):
    claims(report)
    require(report.get("scope")=="bounded_selection_composition","invalid selection scope")
    rows=report["items"]
    require(isinstance(rows,list) and len(rows)<=2000,"selection row budget")
    result=[];ids=set();paths=set();families=Counter();reasons=Counter();pairs=0;residual=0
    for row in rows:
        path=row["ast_path"];i=row["flat_assignment_id"]
        require(pointer(path) and path not in paths and string(row["instance"],1024)
                and string(row["context"],128) and source_location(row["source"])
                and row["family"] in FAMILIES and type(row["historical_residual"]) is bool
                and (i is None or nat(i) and i not in ids),"invalid selection occurrence")
        paths.add(path)
        if i is not None: ids.add(i)
        if row["coverage"]=="partial":
            require("candidate" not in row and string(row["reason"],128),"invalid refusal")
            status="refused";target=None;reasons[row["reason"]]+=1
        else:
            require(row["coverage"]=="selection_composition_candidates" and "reason" not in row
                    and i is not None and row["context"]=="continuous","invalid selection coverage")
            c=row["candidate"];target=c["target"]["signal"];p=c["pairs"]
            require(string(target,1024) and c["family"]==row["family"]
                    and c["model_domain"]=="defined_binary_inputs_only"
                    and all(c[k]=="not_proven" for k in ("guard_feasibility","priority","timing","functional_influence"))
                    and c["permanent_constant"]=="not_inferred","invalid candidate claims")
            require(isinstance(p,list) and len(p)=={"gated_dynamic_bit":38,"package_enum_bit":1,"fixed_packed_word":5}[row["family"]]
                    and type(c["potential_pairs"]) is int and c["potential_pairs"]==len(p),"invalid pair count")
            keys=set()
            for edge in p:
                require(edge["target"]==target and string(edge["source"],1024)
                        and edge["source"]!=target and edge["role"] in {"gate","conditional_data","selector","positional"}
                        and nat(edge["source_bit"],31) and nat(edge["target_bit"],31)
                        and edge["target_packed_indices"]==[]
                        and isinstance(edge["source_packed_indices"],list)
                        and len(edge["source_packed_indices"])<=1
                        and all(nat(v,31) for v in edge["source_packed_indices"]),"invalid candidate coordinate")
                key=(edge["source"],tuple(edge["source_packed_indices"]),edge["source_bit"],edge["target_bit"],edge["role"])
                require(key not in keys,"duplicate candidate coordinate");keys.add(key)
            status="candidate";families[row["family"]]+=1;pairs+=len(p);residual+=int(row["historical_residual"])
        result.append({"record_id":"selection_composition:"+path,"status":status,"target":target,
                       "assignment_id":i,"outer_index":None,"payload":row})
    n=sum(families.values())
    expected={"roots":len(rows),"supported":n,"partial":len(rows)-n,"supported_residual":residual,
              "supported_by_family":dict(families),"potential_pairs":pairs,"truncated":False}
    require(report["counts"]==expected and report["partial_reasons"]==dict(reasons) and pairs<=32768,
            "selection counts disagree")
    return result


def nba_records(report):
    claims(report)
    require(report.get("scope")=="explicit_packed_word_binary_event_local"
            and report.get("model_domain")=="defined_binary_inputs_only"
            and report.get("global_writer_completeness")==report.get("guard_feasibility")=="not_proven"
            and report.get("guaranteed_cycles") is None,"invalid NBA scope or claims")
    target=report["target"];rows=report["items"]
    require(string(target,1024) and isinstance(rows,list) and 1<=len(rows)<=32,"NBA row budget")
    result=[];lanes=set();paths=set();all_sites=set();site_count=0;truth_count=0
    for row in rows:
        lane=row["outer_index"];path=row["process_ast_path"]
        require(nat(lane,31) and lane not in lanes and pointer(path) and path not in paths
                and row["target"]==target and row["bits_lsb_first"]==list(range(32))
                and type(row["event_steps"]) is int and row["event_steps"]==1
                and row["guaranteed_cycles"] is None,"invalid NBA process")
        lanes.add(lane);paths.add(path)
        ev=row["events"];coords=row["guard_coordinates"]
        require(isinstance(ev,list) and len(ev)==2 and {e["edge"] for e in ev}=={"PosEdge","NegEdge"}
                and len({e["signal"] for e in ev})==2 and all(string(e["signal"],1024) for e in ev),
                "invalid NBA events")
        require(isinstance(coords,list) and len(coords)<=4
                and all(string(c["signal"],1024) and nat(c["bit"],31) for c in coords)
                and len({(c["signal"],c["bit"]) for c in coords})==len(coords),"invalid guard coordinates")
        writes=row["write_sites"]
        require(isinstance(writes,list) and 1<=len(writes)<=8,"invalid NBA write sites")
        sites={}
        for w in writes:
            loc=w["ast_path"]
            require(pointer(loc) and loc.startswith(path+"/") and loc not in all_sites
                    and (w["flat_assignment_id"] is None or nat(w["flat_assignment_id"]))
                    and source_location(w["source_location"]),"invalid NBA write provenance")
            require((w["kind"]=="local_zero" and type(w["value"]) is int and w["value"]==0)
                    or (w["kind"]=="sampled_word" and string(w["source"],1024)
                        and w["bits_lsb_first"]==list(range(32))),"invalid NBA action")
            sites[loc]=w;all_sites.add(loc)
        truth=row["truth_table"];seen=set()
        require(isinstance(truth,list) and len(truth)==2**len(coords),"incomplete NBA table")
        for t in truth:
            levels=t["levels"];ordered=t["ordered_writes"]
            require(isinstance(levels,list) and len(levels)==len(coords)
                    and all(type(v) is int and v in (0,1) for v in levels)
                    and tuple(levels) not in seen,"invalid NBA valuation")
            seen.add(tuple(levels))
            require(isinstance(ordered,list) and len(ordered)<=len(sites)
                    and len(set(ordered))==len(ordered) and all(w in sites for w in ordered)
                    and t["overwritten_writes"]==ordered[:-1]
                    and t["action"]==(sites[ordered[-1]] if ordered else {"kind":"local_hold"}),
                    "invalid NBA decision/order")
        require(seen==set(product((0,1),repeat=len(coords))),"incomplete NBA valuation domain")
        site_count+=len(sites);truth_count+=len(truth)
        result.append({"record_id":"packed_nba:"+path,"status":"candidate","target":target,
                       "assignment_id":None,"outer_index":lane,"payload":row})
    missing=report["unobserved_lanes"]
    require(isinstance(missing,list) and all(nat(v,31) for v in missing)
            and len(set(missing))==len(missing) and not lanes.intersection(missing)
            and report["observed_lanes"]==sorted(lanes)
            and lanes.union(missing)==set(range(max(lanes.union(missing))+1)),
            "invalid observed lane partition")
    require(report["counts"]=={"processes":len(rows),"write_sites":site_count,"truth_rows":truth_count}
            and truth_count<=1024,"NBA counts disagree")
    return result


def records(category,report):
    return selection_records(report) if category=="selection_composition" else nba_records(report)


def validate(snapshot):
    try:
        require(isinstance(snapshot,dict) and set(snapshot)=={"schema_version","scope","top","source_fingerprint",
                "input_sha256","channels","limits"} and type(snapshot["schema_version"]) is int
                and snapshot["schema_version"]==1 and snapshot["scope"]==SCHEMA,"unsupported snapshot schema")
        require(string(snapshot["top"],1024) and string(snapshot["source_fingerprint"],1024),"missing provenance")
        hashes=snapshot["input_sha256"]
        require(isinstance(hashes,dict) and set(hashes)==set(INPUTS) and all(sha(v) for v in hashes.values()),
                "invalid input hashes")
        require(snapshot["limits"]==LIMITS,"invalid snapshot limits")
        channels=snapshot["channels"]
        require(isinstance(channels,dict) and channels and set(channels)<=set(CHANNELS),"unknown or empty channels")
        for name,value in channels.items():
            require(isinstance(value,dict) and set(value)=={"producer","report_sha256","report"}
                    and value["producer"]=={"selection_composition":"PR129","packed_nba":"PR130"}[name]
                    and value["report_sha256"]==digest(value["report"]),"producer digest disagreement")
            records(name,value["report"])
    except (KeyError,TypeError,AttributeError,IndexError) as exc:
        raise ValueError("knowledge: malformed snapshot") from exc
    return snapshot


def build_snapshot(folder,*,selection=True,packed_owner=None,packed_target=None):
    require(type(selection) is bool and ((packed_owner is None)==(packed_target is None))
            and (selection or packed_owner is not None),"explicit channel selection required")
    if packed_owner is not None:
        require(string(packed_owner,1024) and string(packed_target,1024)
                and packed_target.startswith(packed_owner+"."),"invalid packed target")
    folder=Path(folder)
    ast_path=folder/INPUTS[0]
    require(ast_path.is_file() and ast_path.stat().st_size<=DEFAULT_BUDGET.max_ast_bytes,"AST byte budget")
    ah=file_sha(ast_path);ast=read_ast(ast_path)
    idx,ih=_load(folder/INPUTS[1],MAX_INDEX_BYTES);graph,gh=_load(folder/INPUTS[2],MAX_GRAPH_BYTES)
    require(idx.get("top")==graph.get("top") and idx.get("schema_version")==graph.get("schema_version")==1
            and string(idx.get("source_fingerprint"),1024)
            and idx["source_fingerprint"]==graph.get("source_fingerprint"),"index/graph provenance mismatch")
    hashes=dict(zip(INPUTS,(ah,ih,gh)));channels={}
    def add(name,producer,report):
        channels[name]={"producer":producer,"report_sha256":digest(report),"report":report}
    if selection: add("selection_composition","PR129",audit_selection_composition(ast,idx,graph))
    if packed_owner is not None: add("packed_nba","PR130",audit_packed_nba(ast,idx,graph,packed_owner,packed_target))
    require(all(file_sha(folder/k)==v for k,v in hashes.items()),"inputs changed during build")
    return validate({"schema_version":1,"scope":SCHEMA,"top":idx["top"],
            "source_fingerprint":idx["source_fingerprint"],"input_sha256":hashes,
            "channels":channels,"limits":dict(LIMITS)})


def export_snapshot(folder,out,**kwargs):
    out=Path(out)
    require(not out.exists() and not out.is_symlink(),"output already exists")
    snapshot=build_snapshot(folder,**kwargs)
    raw=_compact_bytes(snapshot)
    require(len(raw)<=MAX_SNAPSHOT_BYTES,"snapshot byte budget")
    out.parent.mkdir(parents=True,exist_ok=True);tmp=None
    try:
        with tempfile.NamedTemporaryFile(dir=out.parent,delete=False) as stream:
            tmp=Path(stream.name);stream.write(raw)
        os.link(tmp,out)
    finally:
        if tmp is not None: tmp.unlink(missing_ok=True)
    return {"status":"passed","snapshot":str(out),"channels":list(snapshot["channels"]),
            "input_sha256":snapshot["input_sha256"]}


def load_snapshot(path):
    snapshot,_=_load(path,MAX_SNAPSHOT_BYTES)
    return validate(snapshot)


def query_knowledge(snapshot,*,category,target=None,status=None,assignment_id=None,outer_index=None,limit=20,offset=0):
    require(category in CHANNELS,"unknown category")
    require(target is None or string(target,1024),"invalid exact target")
    require(status is None or status in ("candidate","refused"),"invalid status")
    require(assignment_id is None or category=="selection_composition" and nat(assignment_id),"invalid assignment filter")
    require(outer_index is None or category=="packed_nba" and nat(outer_index,31),"invalid lane filter")
    require(type(limit) is int and 1<=limit<=MAX_PAGE and nat(offset),"invalid pagination")
    channel=snapshot["channels"].get(category)
    result={"schema_version":1,"scope":SCHEMA,"category":category,"channel_status":"not_published",
            "top":snapshot["top"],"source_fingerprint":snapshot["source_fingerprint"],
            "input_sha256":snapshot["input_sha256"],"producer":None,"report_sha256":None,
            "counts":None,"total":None,"items":[],"offset":offset,"next_offset":None,
            "origin":"stored_local_candidates_not_reexecuted","current_sources":"not_checked_by_query",
            "integrity":"structural_and_digest_check_not_authentication","limits":snapshot["limits"],
            "filter_scope":"exact_target_only; refused selection target not established"}
    if channel is not None:
        report=channel["report"]
        rows=[r for r in records(category,report) if (target is None or r["target"]==target)
              and (status is None or r["status"]==status)
              and (assignment_id is None or r["assignment_id"]==assignment_id)
              and (outer_index is None or r["outer_index"]==outer_index)]
        result.update(channel_status="published",producer=channel["producer"],report_sha256=channel["report_sha256"],
                      counts=report["counts"],total=len(rows),items=rows[offset:offset+limit],
                      next_offset=offset+limit if offset+limit<len(rows) else None)
    require(len(_compact_bytes(result))<=MAX_RESPONSE_BYTES,"response byte budget; reduce limit")
    return deepcopy(result)
