"""PR137: two-bank packed word read, exact shared 6-bit address.

A finite local binary selection model, not a proof of stored values,
reachability, writer completeness, register-file behavior or timing.
"""
from collections import Counter
from .array_dependencies import Unsupported,layout
from .dynamic_conversion_candidates import at_pointer,require
from .selection_composition_candidates import obj,kind,runtime,whole,fixed_literal
from .shared_capture_preparation import _Preparation

WORD="logic[31:0]"
BANK="logic[31:0][31:0]"
ADDRESS="logic[5:0]"
FAMILY="packed_two_bank_read"
MAX_ROWS=2000
MAX_CHOICES=4096
MAX_PAIRS=131072


def matches(node):
    lhs,rhs=obj(node.get("left")),obj(node.get("right"))
    return (kind(lhs)=="NamedValue" and kind(rhs)=="ConditionalOp"
            and all(kind(rhs.get(k))=="ElementSelect" for k in ("left","right"))
            and any(obj(obj(rhs.get(k)).get("value")).get("type")==BANK for k in ("left","right")))


def expand(node,context,resolve,raw,declared):
    require(matches(node) and context=="continuous" and kind(node)=="Assignment"
            and node.get("isNonBlocking") is False and node.get("op") is None
            and node.get("timingControl") is None,"unsupported_read_assignment")
    lhs,rhs=node["left"],node["right"]
    require(node.get("type")==lhs.get("type")==rhs.get("type")==WORD,"read_result_type_disagreement")
    runtime(rhs)
    dst=whole(lhs,WORD,resolve,raw,declared)
    require(dst["bits_lsb_first"]==list(range(32)),"target_coordinate_disagreement")
    cs=rhs.get("conditions")
    require(isinstance(cs,list) and len(cs)==1 and isinstance(cs[0],dict)
            and set(cs[0])=={"expr"},"unsupported_read_condition")
    guard=obj(cs[0]["expr"])
    runtime(guard)
    require(kind(guard)=="ElementSelect" and guard.get("type")=="logic"
            and fixed_literal(obj(guard.get("selector")),5)==5,"unsupported_bank_guard")
    base=obj(guard.get("value"))
    addr=whole(base,ADDRESS,resolve,raw,declared)
    require(addr["bits_lsb_first"]==list(range(6)),"address_coordinate_disagreement")
    banks=[]
    for level,key in ((1,"left"),(0,"right")):
        read=obj(rhs.get(key));runtime(read)
        require(kind(read)=="ElementSelect" and read.get("type")==WORD,"unsupported_bank_word")
        bank=obj(read.get("value"));runtime(bank)
        require(kind(bank)=="NamedValue" and bank.get("type")==BANK,"unsupported_bank_layout")
        signal=resolve(bank)
        require(signal is not None and raw.get(signal)==BANK and declared.get(signal)==layout(BANK),
                "bank_declaration_disagreement")
        sel=obj(read.get("selector"));runtime(sel)
        require(kind(sel)=="RangeSelect" and sel.get("selectionKind")=="Simple"
                and sel.get("type")=="logic[4:0]"
                and fixed_literal(obj(sel.get("left")),5)==4
                and fixed_literal(obj(sel.get("right")),5)==0,"unsupported_lane_selector")
        source=obj(sel.get("value"))
        require(whole(source,ADDRESS,resolve,raw,declared)==addr
                and source.get("symbol")==base.get("symbol"),"selector_address_identity_disagreement")
        banks.append({"guard_level":level,"signal":signal,"declared_type":BANK,
                      "outer_indices":list(range(32)),"inner_bits_lsb_first":list(range(32))})
    require(len({dst["signal"],addr["signal"],*(b["signal"] for b in banks)})==4,
            "overlapping_endpoint_identity")
    by_level={b["guard_level"]:b["signal"] for b in banks}
    choices=[{"address_value":a,"guard_level":a//32,"source":by_level[a//32],
              "source_packed_indices":[a%32]} for a in range(64)]
    # Compressed relation: every choice copies all 32 inner positions.
    # Count data pairs with address multiplicity, not graph edges.
    return {"family":FAMILY,"target":dst,"address":addr,"banks":banks,
            "bank_guard_bit":5,"lane_selector_bits_lsb_first":list(range(5)),
            "choices":choices,"inner_mapping":[{"source_bit":i,"target_bit":i} for i in range(32)],
            "potential_data_pairs":64*32,"control_coordinates":[
                {"signal":addr["signal"],"bit":i,"role":"bank_guard" if i==5 else "lane_selector"}
                for i in range(6)],
            "representation":"address_partition_and_shared_inner_copy",
            "model_domain":"defined_binary_inputs_only","out_of_range_binary_address":False,
            "bank_values":"not_inferred","address_reachability":"not_proven",
            "writer_completeness":"not_proven","functional_influence":"not_proven",
            "timing":"not_proven","permanent_constant":"not_inferred"}


def audit_packed_read_mux(ast,index,graph,*,_prepared=None):
    p=_Preparation(ast,index,graph) if _prepared is None else _prepared
    census,residual,replay,cap,resolver,raw,declared,_,flat,edges=p.common(ast,index,graph)
    rows=[];choices=pairs=0
    for occ in census["items"]:
        node=at_pointer(ast,occ["ast_path"])
        if not matches(node):continue
        if len(rows)>=MAX_ROWS:raise ValueError("packed_read_mux_row_budget")
        row={k:occ[k] for k in ("ast_path","instance","context","source","historical_status","flat_assignment_id")}
        i=row["flat_assignment_id"]
        row.update(family=FAMILY,coverage="partial",historical_residual=i in residual)
        try:
            require(i is not None and i in cap,"missing_exact_capture")
            original,owner,partial=cap[i]
            require(original is node and owner==row["instance"],"capture_identity_disagreement")
            require(not partial,"unsupported_procedural_context")
            c=expand(node,row["context"],lambda e:resolver.resolve_exact(owner,e),raw,declared)
            h=flat["items"][i]
            require(h["target"]==c["target"]["signal"] and replay["items"][i]["target_selection"]=={"kind":"whole"},
                    "historical_target_selection_disagreement")
            require(h["coverage"]=="partial" and h["edge_count"]==0 and not edges[i]
                    and h["constant_target_bits"]==[],"historical_position_evidence_outside_scope")
        except Unsupported as exc:
            if "budget" in str(exc):raise
            row["reason"]=str(exc)
        else:
            choices+=len(c["choices"]);pairs+=c["potential_data_pairs"]
            if choices>MAX_CHOICES or pairs>MAX_PAIRS:raise ValueError("packed_read_mux_coordinate_budget")
            row.update(coverage="packed_read_mux_candidates",candidate=c)
        rows.append(row)
    good=[r for r in rows if "candidate" in r]
    return {"schema_version":1,"scope":"bounded_packed_two_bank_read",
            "counts":{"roots":len(rows),"supported":len(good),"partial":len(rows)-len(good),
                      "supported_residual":sum(r["historical_residual"] for r in good),
                      "choices":choices,"potential_data_pairs":pairs,
                      "control_coordinates":6*len(good),"truncated":False},
            "items":rows,"partial_reasons":dict(Counter(r["reason"] for r in rows if "reason" in r)),
            "historical_replay_exact":True,"historical_graph_promoted":False,"new_historical_edges":0,
            "functional_influence":"not_proven","design_coverage":"not_measured"}
