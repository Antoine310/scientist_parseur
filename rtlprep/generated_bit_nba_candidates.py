"""PR140: narrow event-local indexed NBA copies in elaborated generate iterations."""
from collections import Counter, defaultdict
from .array_dependencies import Unsupported
from .constant_indices import evaluate, scope_constants
from .dynamic_conversion_candidates import at_pointer, require
from .selection_composition_candidates import obj, kind, runtime, whole
from .shared_capture_preparation import _Preparation
from .walker_exclusion_audit import ancestors
from .typed_layout import identity
from .enum_member_writes import SYMBOL

WORD="logic[31:0]"
MAX_ROWS=2000
MAX_SITES=20000


def matches(node,context):
    a,b=obj(node.get("left")),obj(node.get("right"))
    return (context=="AlwaysFF" and kind(a)==kind(b)=="ElementSelect"
            and obj(a.get("value")).get("type")==obj(b.get("value")).get("type")==WORD
            and kind(a.get("selector"))==kind(b.get("selector"))=="NamedValue")


def lexical(chain):
    last=[i for i,(_,n) in enumerate(chain) if kind(n)=="Instance"]
    require(bool(last),"missing_instance_scope")
    scopes=[(p,n) for p,n in chain[last[-1]+1:] if kind(n) in ("GenerateBlockArray","GenerateBlock","Scope")]
    require(len(scopes)==3 and [kind(n) for _,n in scopes]==["GenerateBlockArray","GenerateBlock","GenerateBlock"],
            "unsupported_generate_scope")
    (ap,array),(ip,iteration),(bp,branch)=scopes
    require(ip.startswith(ap+"/members/") and ip[len(ap+"/members/"):].isdigit()
            and bp.startswith(ip+"/members/") and bp[len(ip+"/members/"):].isdigit()
            and iteration.get("isUninstantiated") is False and branch.get("isUninstantiated") is False
            and iteration.get("name")=="" and bool(branch.get("name")),"unproven_active_generate_scope")
    token=array.get("loopVariable");m=SYMBOL.fullmatch(token) if isinstance(token,str) else None
    require(m is not None,"unproven_generate_loop_identity")
    members=iteration.get("members");require(isinstance(members,list),"missing_iteration_members")
    params=[(i,p) for i,p in enumerate(members) if kind(p)=="Parameter"]
    require(len(params)==1,"ambiguous_generate_parameter")
    j,p=params[0];addr=identity(p)
    require(addr is not None and addr!=m.group(1) and p.get("name")==m.group(2)
            and p.get("type")=="integer" and p.get("isLocal") is True
            and p.get("isPort") is False and p.get("isBody") is True
            and not any(kind(x)=="Parameter" for x in branch.get("members",[])),
            "unproven_generate_parameter")
    constants=scope_constants([p])
    require(len(constants)==1 and addr in constants,"unproven_generate_parameter_value")
    _,bit=constants[addr]
    require(type(bit) is int and 0<=bit<32,"generate_index_out_of_range")
    return constants,{"array_ast_path":ap,"iteration_ast_path":ip,"branch_ast_path":bp,
                      "parameter_ast_path":ip+"/members/"+str(j),"parameter":p["name"],"value":bit}


def scalar(expr,resolve,raw,declared):
    ep=whole(expr,"logic",resolve,raw,declared)
    require(ep["bits_lsb_first"]==[0],"scalar_coordinate_disagreement")
    return ep["signal"]


def selected(expr,resolve,raw,declared,constants):
    require(kind(expr)=="ElementSelect" and expr.get("type")=="logic","unsupported_selected_bit")
    runtime(expr)
    base=whole(obj(expr.get("value")),WORD,resolve,raw,declared)
    s=obj(expr.get("selector"))
    require(kind(s)=="NamedValue" and s.get("type")=="integer" and resolve(s) is None,
            "unsupported_generate_selector")
    i=evaluate(s,constants)
    require(type(i) is int and 0<=i<32 and base["bits_lsb_first"]==list(range(32)),
            "unproven_generate_selector")
    return base["signal"],i


def plain(node):
    require(kind(node)=="Assignment" and node.get("type")=="logic"
            and node.get("isNonBlocking") is True and node.get("op") is None
            and node.get("timingControl") is None,"not_plain_bit_nba")


def reset_one(expr):
    require(kind(expr)=="Conversion" and expr.get("type")=="logic","unsupported_reset_literal")
    leaf=obj(expr.get("operand"))
    if kind(leaf)=="Conversion":
        require(leaf.get("type")==WORD,"unsupported_reset_conversion")
        leaf=obj(leaf.get("operand"))
        require(leaf.get("type")=="bit[31:0]","unsupported_reset_width")
    else:
        require(leaf.get("type")=="bit[0:0]","unsupported_reset_width")
    require(kind(leaf)=="IntegerLiteral" and evaluate(expr,{})==1,"unproven_reset_one")


def expand(node,chain,resolve,raw,declared):
    plain(node);require(matches(node,"AlwaysFF"),"unsupported_generated_copy")
    constants,scope=lexical(chain)
    dst,di=selected(node["left"],resolve,raw,declared,constants)
    src,si=selected(node["right"],resolve,raw,declared,constants)
    require(di==si==scope["value"] and dst!=src,"copy_coordinate_disagreement")
    procs=[(p,n) for p,n in chain if kind(n)=="ProceduralBlock"]
    require(len(procs)==1,"unproven_process_identity")
    path,proc=procs[0];body=obj(proc.get("body"));timing=obj(body.get("timing"))
    require(proc.get("procedureKind")=="AlwaysFF" and kind(body)=="Timed"
            and kind(timing)=="EventList","unsupported_process_timing")
    events=timing.get("events")
    require(isinstance(events,list) and len(events)==2
            and all(kind(e)=="SignalEvent" and e.get("iffCondition") is None and e.get("iff") is None for e in events)
            and [e.get("edge") for e in events]==["PosEdge","NegEdge"],"unsupported_event_list")
    clk,rst=[scalar(obj(e.get("expr")),resolve,raw,declared) for e in events]
    require(len({clk,rst,src,dst})==4,"overlapping_control_identity")
    stmt=obj(body.get("stmt"));cs=stmt.get("conditions")
    require(kind(stmt)=="Conditional" and stmt.get("check","None")=="None"
            and isinstance(cs,list) and len(cs)==1 and isinstance(cs[0],dict) and set(cs[0])=={"expr"},
            "unsupported_reset_conditional")
    cond=obj(cs[0]["expr"]);runtime(cond)
    require(kind(cond)=="UnaryOp" and cond.get("op")=="LogicalNot" and cond.get("type")=="logic"
            and scalar(obj(cond.get("operand")),resolve,raw,declared)==rst,"reset_event_guard_disagreement")
    a,b=obj(stmt.get("ifTrue")),obj(stmt.get("ifFalse"))
    require(kind(a)==kind(b)=="ExpressionStatement" and b.get("expr") is node
            and chain[-1][0]==path+"/body/stmt/ifFalse/expr","unsupported_process_body")
    reset=obj(a.get("expr"));plain(reset)
    require(selected(obj(reset.get("left")),resolve,raw,declared,constants)==(dst,di),
            "reset_coordinate_disagreement")
    reset_one(obj(reset.get("right")))
    return {"family":"generated_index_bit_nba","source":src,"target":dst,"bit":di,
            "generate_scope":scope,"process_ast_path":path,"reset_ast_path":path+"/body/stmt/ifTrue/expr",
            "events":[{"edge":"PosEdge","signal":clk},{"edge":"NegEdge","signal":rst}],
            "reset_signal":rst,"reset_value":1,
            "pairs":[{"source":src,"source_bit":si,"target":dst,"target_bit":di,"role":"event_local_sampled_copy"}],
            "truth_table":[{"reset_level":r,"source_value":d,"scheduled_value":1 if r==0 else d}
                           for r in (0,1) for d in (0,1)],
            "observation":"nba_value_scheduled_at_process_activation","model_domain":"defined_binary_inputs_only",
            "global_writer_completeness":"not_proven","guard_feasibility":"not_proven",
            "functional_influence":"not_proven","guaranteed_cycles":None,"permanent_constant":"not_inferred"}


def audit_generated_bit_nba(ast,index,graph,*,_prepared=None):
    p=_Preparation(ast,index,graph) if _prepared is None else _prepared
    census,residual,replay,cap,resolver,raw,declared,_,flat,edges=p.common(ast,index,graph)
    observed=defaultdict(list)
    by_path={}
    for occ in census["items"]:
        path=occ["ast_path"];by_path[path]=occ
        if len(by_path)>MAX_SITES:raise ValueError("generated_nba_site_budget")
        node=at_pointer(ast,path);lhs=obj(node.get("left"))
        base=obj(lhs.get("value")) if kind(lhs)=="ElementSelect" else lhs
        if kind(base)!="NamedValue" or occ["instance"] is None:continue
        sig=resolver.resolve_exact(occ["instance"],base)
        if sig is None:continue
        i=occ["flat_assignment_id"]
        observed[sig].append({"ast_path":path,"context":occ["context"],"flat_assignment_id":i,
            "historical_selection":replay["items"][i].get("target_selection") if i is not None else None})
    rows=[];lanes=set()
    for occ in census["items"]:
        path=occ["ast_path"];node=at_pointer(ast,path)
        if not matches(node,occ["context"]):continue
        if len(rows)>=MAX_ROWS:raise ValueError("generated_nba_row_budget")
        row={k:occ[k] for k in ("ast_path","instance","context","source","historical_status","flat_assignment_id")}
        i=row["flat_assignment_id"];row.update(family="generated_index_bit_nba",coverage="partial",historical_residual=i in residual)
        try:
            require(i is not None and i in cap,"missing_exact_capture")
            original,owner,partial=cap[i]
            require(original is node and owner==row["instance"] and not partial,"capture_identity_disagreement")
            require(i in residual,"outside_historical_residual_inventory")
            c=expand(node,ancestors(ast,path),lambda e:resolver.resolve_exact(owner,e),raw,declared)
            h=flat["items"][i];access=replay["items"][i];bit=c["bit"];dst=c["target"]
            sel={"kind":"bit","index":bit}
            require(h["target"]==access["target"]==dst and access["target_selection"]==sel
                    and access.get("events")==c["events"] and access.get("nonblocking") is True
                    and h.get("reason")=="unvalidated_ast_positions"
                    and h["coverage"]=="partial" and h["edge_count"]==0 and not edges[i]
                    and h["constant_target_bits"]==[],"historical_copy_disagreement")
            require(access.get("source_segments")==[{"source":c["source"],"selection":sel,
                    "rhs_lsb":0,"rhs_msb":0,"target_lsb":bit,"target_msb":bit}],
                    "historical_source_selection_disagreement")
            reset=by_path.get(c["reset_ast_path"],{});ri=reset.get("flat_assignment_id")
            require(ri is not None and ri in cap and cap[ri][0] is at_pointer(ast,c["reset_ast_path"])
                    and cap[ri][1]==owner and not cap[ri][2],"missing_exact_reset_capture")
            rh=flat["items"][ri];ra=replay["items"][ri]
            require(rh["target"]==dst and rh["constant_target_bits"]==[bit] and not edges[ri]
                    and ra["target_selection"]==sel and ra.get("events")==c["events"]
                    and ra.get("nonblocking") is True,"historical_reset_disagreement")
            sites=observed[dst]
            require(all(w["historical_selection"] is not None and w["historical_selection"].get("kind")=="bit"
                        for w in sites),"unproven_observed_target_selection")
            require({w["ast_path"] for w in sites if w["historical_selection"]==sel}=={path,c["reset_ast_path"]},
                    "overlapping_observed_bit_writers")
            require((dst,bit) not in lanes,"duplicate_candidate_lane")
            c.update(reset_flat_assignment_id=ri,historical_guards=access.get("guards",[]),
                     reset_historical_guards=ra.get("guards",[]),observed_direct_target_sites=sites,
                     writer_observation_scope="direct_named_base_active_census_only")
        except Unsupported as exc:
            if "budget" in str(exc):raise
            row["reason"]=str(exc)
        else:
            lanes.add((dst,bit));row.update(coverage="generated_bit_nba_candidates",candidate=c)
        rows.append(row)
    good=[r for r in rows if "candidate" in r]
    return {"schema_version":1,"scope":"bounded_generated_index_bit_nba",
            "counts":{"roots":len(rows),"supported":len(good),"partial":len(rows)-len(good),
                      "supported_residual":sum(r["historical_residual"] for r in good),
                      "potential_pairs":len(good),"truth_rows":4*len(good),"truncated":False},
            "items":rows,"partial_reasons":dict(Counter(r["reason"] for r in rows if "reason" in r)),
            "historical_replay_exact":True,"historical_graph_promoted":False,"new_historical_edges":0,
            "functional_influence":"not_proven","design_coverage":"not_measured"}
