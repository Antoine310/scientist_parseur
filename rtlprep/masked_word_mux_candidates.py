"""PR141: binary local word mux with a replicated inverted scalar mask."""
from collections import Counter
from itertools import product
from .array_dependencies import Unsupported
from .dynamic_conversion_candidates import at_pointer, require
from .selection_composition_candidates import obj, kind, runtime, whole, fixed_literal
from .signed_word_mux_candidates import concat
from .shared_capture_preparation import _Preparation

WORD="logic[31:0]"
SIGNED="logic signed[31:0]"
FAMILY="scalar_masked_word_or_signed_copy"
MAX_ROWS=2000
MAX_COORDINATES=32768


def matches(node):
    lhs,rhs=obj(node.get("left")),obj(node.get("right"))
    cs=rhs.get("conditions");mask=obj(rhs.get("left"))
    return (kind(lhs)=="NamedValue" and lhs.get("type")==WORD
            and kind(rhs)=="ConditionalOp" and isinstance(cs,list) and len(cs)==1
            and kind(obj(cs[0]).get("expr"))=="NamedValue"
            and kind(mask)=="BinaryOp" and mask.get("op")=="BinaryAnd"
            and kind(mask.get("right"))=="Replication" and kind(rhs.get("right"))=="Conversion")


def expand(node,context,resolve,raw,declared):
    require(matches(node) and context=="continuous" and kind(node)=="Assignment"
            and node.get("isNonBlocking") is False and node.get("op") is None
            and node.get("timingControl") is None,"unsupported_masked_mux_assignment")
    lhs,rhs=node["left"],node["right"]
    require(node.get("type")==rhs.get("type")==WORD,"masked_mux_type_disagreement")
    runtime(rhs)
    dst=whole(lhs,WORD,resolve,raw,declared)
    cond=rhs["conditions"][0]
    require(isinstance(cond,dict) and set(cond)=={"expr"},"unsupported_conditional_pattern")
    select=whole(obj(cond["expr"]),"logic",resolve,raw,declared)
    masked=obj(rhs.get("left"));rep=obj(masked.get("right"))
    runtime(masked,rep)
    require(masked.get("type")==rep.get("type")==WORD
            and fixed_literal(obj(rep.get("count")),32)==32,"unsupported_mask_replication")
    a=whole(obj(masked.get("left")),WORD,resolve,raw,declared)
    inv,=concat(obj(rep.get("concat")),"logic[0:0]",1)
    runtime(inv)
    require(kind(inv)=="UnaryOp" and inv.get("type")=="logic" and inv.get("op")=="BitwiseNot",
            "unsupported_mask_inversion")
    image=whole(obj(inv.get("operand")),"logic",resolve,raw,declared)
    conversion=obj(rhs.get("right"));call=obj(conversion.get("operand"));args=call.get("arguments")
    runtime(conversion,call)
    require(conversion.get("type")==WORD and kind(call)=="Call"
            and call.get("type")==SIGNED and call.get("subroutine")=="$signed"
            and isinstance(args,list) and len(args)==1,"unsupported_same_width_signed_call")
    b=whole(obj(args[0]),WORD,resolve,raw,declared)
    require(all(e["bits_lsb_first"]==list(range(32)) for e in (dst,a,b))
            and select["bits_lsb_first"]==image["bits_lsb_first"]==[0],
            "masked_mux_coordinate_disagreement")
    require(len({e["signal"] for e in (dst,a,b,select,image)})==5,"overlapping_endpoint_identity")
    def pairs(e):
        return [{"source":e["signal"],"source_bit":i,"target":dst["signal"],"target_bit":i,
                 "role":"positional"} for i in range(32)]
    branches=[
        {"name":"signed_copy","guard_levels":[[0,0],[0,1]],"pairs":pairs(b),"local_values":[]},
        {"name":"masked_copy","guard_levels":[[1,0]],"pairs":pairs(a),"local_values":[]},
        {"name":"masked_zero","guard_levels":[[1,1]],"pairs":[],
         "local_values":[{"target":dst["signal"],"target_bit":i,"value":0} for i in range(32)]}]
    return {"family":FAMILY,"target":dst,"masked_word":a,"signed_word":b,
            "control_coordinates":[{"signal":e["signal"],"bit":0} for e in (select,image)],
            "mask":{"operator":"BinaryAnd","inversion":"BitwiseNot","replication":32},
            "conversion_chain":[{"kind":"$signed","type":SIGNED},{"kind":"conversion","type":WORD}],
            "branches":branches,
            "truth_table":[{"levels":[s,i],"branch":"signed_copy" if not s else "masked_zero" if i else "masked_copy"}
                           for s,i in product((0,1),repeat=2)],
            "potential_pairs":64,"local_value_records":32,"truth_rows":4,
            "model_domain":"defined_binary_inputs_only","functional_influence":"not_proven",
            "guard_feasibility":"not_proven","priority":"not_proven","timing":"not_proven",
            "permanent_constant":"not_inferred"}


def audit_masked_word_mux(ast,index,graph,*,_prepared=None):
    p=_Preparation(ast,index,graph) if _prepared is None else _prepared
    census,residual,replay,cap,resolver,raw,declared,_,flat,edges=p.common(ast,index,graph)
    rows=[];pairs=values=truth=controls=0
    for occ in census["items"]:
        node=at_pointer(ast,occ["ast_path"])
        if not matches(node):continue
        if len(rows)>=MAX_ROWS:raise ValueError("masked_mux_row_budget")
        row={k:occ[k] for k in ("ast_path","instance","context","source","historical_status","flat_assignment_id")}
        i=row["flat_assignment_id"]
        row.update(family=FAMILY,coverage="partial",historical_residual=i in residual)
        try:
            require(i is not None and i in cap,"missing_exact_capture")
            original,owner,partial=cap[i]
            require(original is node and owner==row["instance"],"capture_identity_disagreement")
            require(not partial,"unsupported_procedural_context")
            require(i in residual,"outside_historical_residual_inventory")
            c=expand(node,row["context"],lambda e:resolver.resolve_exact(owner,e),raw,declared)
            h=flat["items"][i];access=replay["items"][i]
            require(h["target"]==access["target"]==c["target"]["signal"]
                    and access["target_selection"]=={"kind":"whole"},"historical_target_selection_disagreement")
            require(h["coverage"]=="partial" and h["edge_count"]==0 and not edges[i]
                    and h["constant_target_bits"]==[] and h.get("reason")=="partial_bit_access"
                    and access.get("reason")=="unsupported_rhs_ConditionalOp"
                    and not access.get("guards") and not access.get("events"),
                    "historical_position_evidence_outside_scope")
        except Unsupported as exc:
            if "budget" in str(exc):raise
            row["reason"]=str(exc)
        else:
            pairs+=c["potential_pairs"];values+=c["local_value_records"];truth+=c["truth_rows"]
            controls+=len(c["control_coordinates"])
            if pairs+values+truth+controls>MAX_COORDINATES:raise ValueError("masked_mux_coordinate_budget")
            row.update(coverage="masked_word_mux_candidates",candidate=c)
        rows.append(row)
    good=[r for r in rows if "candidate" in r]
    return {"schema_version":1,"scope":"bounded_masked_word_mux",
            "counts":{"roots":len(rows),"supported":len(good),"partial":len(rows)-len(good),
                      "supported_residual":sum(r["historical_residual"] for r in good),
                      "potential_pairs":pairs,"local_value_records":values,"truth_rows":truth,
                      "control_coordinates":controls,"truncated":False},
            "items":rows,"partial_reasons":dict(Counter(r["reason"] for r in rows if "reason" in r)),
            "historical_replay_exact":True,"historical_graph_promoted":False,"new_historical_edges":0,
            "functional_influence":"not_proven","design_coverage":"not_measured"}
