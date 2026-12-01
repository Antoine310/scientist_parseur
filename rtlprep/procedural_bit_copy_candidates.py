"""PR138: occurrence-local scalar projection inside partial AlwaysComb.

The enclosing control path is preserved as syntax, not evaluated. Observed
whole-target assignment sites are not a complete writer inventory.
"""
from collections import Counter, defaultdict
from .array_dependencies import Unsupported
from .dynamic_conversion_candidates import at_pointer, require
from .selection_composition_candidates import obj, kind, runtime, whole, fixed_literal
from .shared_capture_preparation import _Preparation

WORD="logic[31:0]"
FAMILY="procedural_fixed_bit_copy"
MAX_ROWS=2000
MAX_PATH_DEPTH=128
MAX_OBSERVED_WRITERS=20000


def matches(node,context):
    lhs,rhs=obj(node.get("left")),obj(node.get("right"))
    return (context=="AlwaysComb" and kind(lhs)=="NamedValue" and lhs.get("type")=="logic"
            and kind(rhs)=="ElementSelect" and obj(rhs.get("value")).get("type")==WORD
            and kind(rhs.get("selector"))=="IntegerLiteral")


def expand(node,context,resolve,raw,declared):
    require(matches(node,context) and kind(node)=="Assignment"
            and node.get("isNonBlocking") is False and node.get("op") is None
            and node.get("timingControl") is None,"unsupported_procedural_projection")
    lhs,rhs=node["left"],node["right"]
    require(node.get("type")==lhs.get("type")==rhs.get("type")=="logic",
            "projection_result_type_disagreement")
    runtime(rhs)
    dst=whole(lhs,"logic",resolve,raw,declared)
    src=whole(obj(rhs.get("value")),WORD,resolve,raw,declared)
    bit=fixed_literal(obj(rhs.get("selector")),31)
    require(dst["bits_lsb_first"]==[0] and src["bits_lsb_first"]==list(range(32))
            and src["signal"]!=dst["signal"],"projection_coordinate_disagreement")
    return {"family":FAMILY,"target":dst,"source":src,
            "pairs":[{"source":src["signal"],"source_bit":bit,"target":dst["signal"],
                      "target_bit":0,"role":"statement_local_copy"}],
            "truth_table":[{"source_value":0,"assigned_value":0},{"source_value":1,"assigned_value":1}],
            "potential_pairs":1,"model_domain":"defined_binary_inputs_only",
            "observation":"rhs_at_assignment_evaluation_not_final_target",
            "guard_feasibility":"not_proven","priority":"not_proven","writer_completeness":"not_proven",
            "functional_influence":"not_proven","timing":"not_proven","permanent_constant":"not_inferred"}


def control_path(ast,path,*,require_inside=True):
    """Exact ancestry receipts, with no interpretation of case labels/guards."""
    parts=path.split("/")
    require(path.startswith("/") and len(parts)<=MAX_PATH_DEPTH+1,"control_path_depth_budget")
    process=None; controls=[]
    for i in range(1,len(parts)):
        p="/".join(parts[:i+1]);v=at_pointer(ast,p)
        if not isinstance(v,dict):continue
        k=v.get("kind");rest=parts[i+1:]
        if k=="ProceduralBlock":
            require(process is None and v.get("procedureKind")=="AlwaysComb"
                    and rest[:1]==["body"],"unsupported_projection_process")
            process=p
        elif process is not None and rest:
            if k=="Conditional":
                branch=rest[0]
                cs=v.get("conditions")
                require(branch in ("ifTrue","ifFalse") and isinstance(cs,list)
                        and len(cs)==1 and isinstance(cs[0],dict) and set(cs[0])=={"expr"}
                        and isinstance(cs[0]["expr"],dict),"unsupported_projection_if_path")
                controls.append({"ast_path":p,"kind":"Conditional","branch":branch,
                                 "condition_ast_path":p+"/conditions/0/expr"})
            elif k=="Case":
                mode=v.get("condition")
                require(mode in ("Normal","Inside") and isinstance(v.get("expr"),dict)
                        and isinstance(v.get("items"),list),"unsupported_projection_case_path")
                require(len(rest)>=3 and rest[0]=="items" and rest[1].isdigit()
                        and rest[2]=="stmt" and int(rest[1])<len(v["items"]),
                        "unsupported_projection_case_branch")
                n=int(rest[1]);entry=v["items"][n]
                require(isinstance(entry,dict) and isinstance(entry.get("expressions"),list)
                        and bool(entry["expressions"]),"unsupported_projection_case_labels")
                controls.append({"ast_path":p,"kind":"Case","mode":mode,"item_index":n,
                                 "selector_ast_path":p+"/expr",
                                 "labels_ast_path":p+f"/items/{n}/expressions"})
            elif k not in ("Block","List","StatementList","ExpressionStatement",None):
                raise Unsupported("unsupported_projection_ancestor")
    require(process is not None and (not require_inside or any(x.get("mode")=="Inside" for x in controls)),
            "missing_case_inside_ancestor")
    require(kind(at_pointer(ast,path))=="Assignment","projection_path_not_assignment")
    return {"process_ast_path":process,"controls":controls,"interpretation":"syntax_only"}


def audit_procedural_bit_copy(ast,index,graph,*,_prepared=None):
    p=_Preparation(ast,index,graph) if _prepared is None else _prepared
    census,residual,replay,cap,resolver,raw,declared,_,flat,edges=p.common(ast,index,graph)
    rows=[];pairs=0
    observed=defaultdict(list)
    for occ in census["items"]:
        node=at_pointer(ast,occ["ast_path"]);lhs=obj(node.get("left"))
        if kind(lhs)=="NamedValue" and occ["instance"] is not None:
            sig=resolver.resolve_exact(occ["instance"],lhs)
            if sig is not None:
                observed[sig].append({"ast_path":occ["ast_path"],"context":occ["context"],
                    "flat_assignment_id":occ["flat_assignment_id"],"rhs_kind":kind(node.get("right"))})
    if sum(map(len,observed.values()))>MAX_OBSERVED_WRITERS:raise ValueError("projection_writer_budget")
    for occ in census["items"]:
        node=at_pointer(ast,occ["ast_path"])
        if not matches(node,occ["context"]):continue
        if len(rows)>=MAX_ROWS:raise ValueError("projection_row_budget")
        row={k:occ[k] for k in ("ast_path","instance","context","source","historical_status","flat_assignment_id")}
        i=row["flat_assignment_id"];row.update(family=FAMILY,coverage="partial",historical_residual=i in residual)
        try:
            require(i is not None and i in cap,"missing_exact_capture")
            original,owner,partial=cap[i]
            require(original is node and owner==row["instance"],"capture_identity_disagreement")
            require(i in residual,"outside_historical_residual_inventory")
            require(partial and replay["items"][i].get("reason")=="unsupported_procedural_context",
                    "not_partial_procedural_context")
            c=expand(node,row["context"],lambda e:resolver.resolve_exact(owner,e),raw,declared)
            path=control_path(ast,row["ast_path"])
            h=flat["items"][i]
            require(h["target"]==c["target"]["signal"] and replay["items"][i]["target_selection"]=={"kind":"whole"},
                    "historical_target_selection_disagreement")
            require(h["coverage"]=="partial" and h["edge_count"]==0 and not edges[i]
                    and h["constant_target_bits"]==[],"historical_position_evidence_outside_scope")
            writers=observed[c["target"]["signal"]]
            require(sum(w["ast_path"]==row["ast_path"] for w in writers)==1,
                    "missing_observed_writer_identity")
            c.update(control_path=path,historical_guards=replay["items"][i].get("guards",[]),
                     observed_whole_target_sites=writers,
                     writer_observation_scope="exact_named_lhs_in_active_census_only")
        except Unsupported as exc:
            if "budget" in str(exc):raise
            row["reason"]=str(exc)
        else:
            pairs+=1;row.update(coverage="procedural_bit_copy_candidates",candidate=c)
        rows.append(row)
    good=[r for r in rows if "candidate" in r]
    return {"schema_version":1,"scope":"bounded_procedural_fixed_bit_copy",
            "counts":{"roots":len(rows),"supported":len(good),"partial":len(rows)-len(good),
                      "supported_residual":sum(r["historical_residual"] for r in good),
                      "potential_pairs":pairs,"truncated":False},
            "items":rows,"partial_reasons":dict(Counter(r["reason"] for r in rows if "reason" in r)),
            "historical_replay_exact":True,"historical_graph_promoted":False,"new_historical_edges":0,
            "functional_influence":"not_proven","design_coverage":"not_measured"}
