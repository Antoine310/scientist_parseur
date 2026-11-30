"""PR135: exact enum-selected duplicate word or gated sign extension.

Only the observed 32->64 bit shape, with a same-width signed call and
unsigned conversion. Binary local candidates, not a shift/rotate proof.
"""
from collections import Counter
from itertools import product
from .array_dependencies import Unsupported
from .dynamic_conversion_candidates import at_pointer, require
from .enum_word_mux_candidates import enum_guard, has_enum_guard
from .selection_composition_candidates import obj, kind, runtime, whole, fixed_literal
from .shared_capture_preparation import _Preparation
from .typed_layout import Types

WORD="logic[31:0]"
WIDE="logic[63:0]"
SIGNED="logic signed[63:0]"
MAX_ROWS=2000
MAX_COORDINATES=32768
FAMILY="enum_duplicate_or_gated_sign"


def matches(node):
    lhs,rhs=obj(node.get("left")),obj(node.get("right"))
    cs=rhs.get("conditions")
    return (kind(lhs)=="NamedValue" and lhs.get("type")==WIDE
            and kind(rhs)=="ConditionalOp" and isinstance(cs,list) and len(cs)==1
            and has_enum_guard(obj(obj(cs[0]).get("expr")))
            and kind(rhs.get("left"))=="Concatenation"
            and kind(rhs.get("right"))=="Conversion")


def concat(e,typ,n):
    require(kind(e)=="Concatenation" and e.get("type")==typ
            and isinstance(e.get("operands"),list) and len(e["operands"])==n,
            "unsupported_concat_shape")
    runtime(e)
    return list(map(obj,e["operands"]))


def expand(node,context,types,resolve,raw,declared):
    require(matches(node) and context=="continuous" and kind(node)=="Assignment"
            and node.get("isNonBlocking") is False and node.get("op") is None
            and node.get("timingControl") is None,"unsupported_sign_mux_assignment")
    lhs,rhs=node["left"],node["right"]
    require(node.get("type")==lhs.get("type")==rhs.get("type")==WIDE,
            "sign_mux_result_type_disagreement")
    runtime(rhs)
    dst=whole(lhs,WIDE,resolve,raw,declared)
    require(dst["bits_lsb_first"]==list(range(64)),"target_coordinate_disagreement")
    cond=rhs["conditions"][0]
    require(isinstance(cond,dict) and set(cond)=={"expr"},"unsupported_conditional_pattern")
    guard=enum_guard(obj(cond["expr"]),types,resolve,raw)
    require(guard["width"]==7 and len(guard["comparisons"])==1,"unsupported_enum_guard_domain")
    high,low=concat(obj(rhs.get("left")),WIDE,2)
    src=whole(low,WORD,resolve,raw,declared)
    def same(e):
        require(whole(e,WORD,resolve,raw,declared)==src and e.get("symbol")==low.get("symbol"),
                "duplicate_word_identity_disagreement")
    same(high)
    require(src["bits_lsb_first"]==list(range(32)),"word_coordinate_disagreement")
    conversion=obj(rhs.get("right"));call=obj(conversion.get("operand"))
    runtime(conversion,call)
    args=call.get("arguments")
    require(kind(conversion)=="Conversion" and conversion.get("type")==WIDE
            and kind(call)=="Call" and call.get("type")==SIGNED
            and call.get("subroutine")=="$signed" and isinstance(args,list) and len(args)==1,
            "unsupported_same_width_signed_call")
    rep,word=concat(obj(args[0]),WIDE,2)
    same(word)
    runtime(rep)
    require(kind(rep)=="Replication" and rep.get("type")==WORD
            and fixed_literal(obj(rep.get("count")),32)==32,"unsupported_sign_replication")
    and_expr,=concat(obj(rep.get("concat")),"logic[0:0]",1)
    runtime(and_expr)
    require(kind(and_expr)=="BinaryOp" and and_expr.get("op")=="BinaryAnd"
            and and_expr.get("type")=="logic","unsupported_sign_gate")
    gate=whole(obj(and_expr.get("left")),"logic",resolve,raw,declared)
    sign=obj(and_expr.get("right"))
    runtime(sign)
    require(kind(sign)=="ElementSelect" and sign.get("type")=="logic"
            and fixed_literal(obj(sign.get("selector")),31)==31,"unsupported_sign_bit")
    same(obj(sign.get("value")))
    require(gate["bits_lsb_first"]==[0] and len({src["signal"],dst["signal"],gate["signal"],guard["signal"]})==4,
            "overlapping_endpoint_identity")
    def pair(source,bit,target_bit,role):
        return {"source":source,"source_bit":bit,"target":dst["signal"],
                "target_bit":target_bit,"role":role}
    lower=[pair(src["signal"],i,i,"positional") for i in range(32)]
    upper=[pair(src["signal"],i,i+32,"positional") for i in range(32)]
    gated=[pair(s,b,i,"gated_sign_input") for i in range(32,64)
           for s,b in ((gate["signal"],0),(src["signal"],31))]
    table=[{"levels":[g,s],"value":g&s} for g,s in product((0,1),repeat=2)]
    branches=[{"name":"enum_true","enum_matches":True,"pairs":lower+upper,"logic":None},
              {"name":"enum_false","enum_matches":False,"pairs":lower+gated,
               "logic":{"operator":"BinaryAnd","coordinates":[{"signal":gate["signal"],"bit":0},
                        {"signal":src["signal"],"bit":31}],"truth_table":table,
                        "target_bits_lsb_first":list(range(32,64))}}]
    return {"family":FAMILY,"target":dst,"enum_guard":guard,"word":src,"gate":gate,
            "conversion_chain":[{"kind":"concatenation","type":WIDE},
                                {"kind":"$signed","type":SIGNED},
                                {"kind":"conversion","type":WIDE}],
            "branches":branches,"potential_pairs":160,"truth_rows":4,
            "model_domain":"defined_binary_inputs_only","functional_influence":"not_proven",
            "guard_feasibility":"not_proven","priority":"not_proven","timing":"not_proven",
            "permanent_constant":"not_inferred"}


def audit_signed_word_mux(ast,index,graph,*,_prepared=None):
    p=_Preparation(ast,index,graph) if _prepared is None else _prepared
    census,residual,replay,cap,resolver,raw,declared,_,flat,edges=p.common(ast,index,graph)
    types=Types(ast)
    if types.truncated:raise ValueError("package_inventory_budget")
    rows=[];pairs=truth=0
    for occ in census["items"]:
        node=at_pointer(ast,occ["ast_path"])
        if not matches(node):continue
        if len(rows)>=MAX_ROWS:raise ValueError("signed_word_mux_row_budget")
        row={k:occ[k] for k in ("ast_path","instance","context","source","historical_status","flat_assignment_id")}
        i=row["flat_assignment_id"]
        row.update(family=FAMILY,coverage="partial",historical_residual=i in residual)
        try:
            require(i is not None and i in cap,"missing_exact_capture")
            original,owner,partial=cap[i]
            require(original is node and owner==row["instance"],"capture_identity_disagreement")
            require(not partial,"unsupported_procedural_context")
            c=expand(node,row["context"],types,lambda e:resolver.resolve_exact(owner,e),raw,declared)
            h=flat["items"][i]
            require(h["target"]==c["target"]["signal"] and replay["items"][i]["target_selection"]=={"kind":"whole"},
                    "historical_target_selection_disagreement")
            require(h["coverage"]=="partial" and h["edge_count"]==0 and not edges[i]
                    and h["constant_target_bits"]==[],"historical_position_evidence_outside_scope")
        except Unsupported as exc:
            if "budget" in str(exc):raise
            row["reason"]=str(exc)
        else:
            pairs+=c["potential_pairs"];truth+=c["truth_rows"]
            if pairs+truth>MAX_COORDINATES:raise ValueError("signed_word_mux_coordinate_budget")
            row.update(coverage="signed_word_mux_candidates",candidate=c)
        rows.append(row)
    good=[r for r in rows if "candidate" in r]
    return {"schema_version":1,"scope":"bounded_signed_word_mux",
            "counts":{"roots":len(rows),"supported":len(good),"partial":len(rows)-len(good),
                      "supported_residual":sum(r["historical_residual"] for r in good),
                      "potential_pairs":pairs,"truth_rows":truth,"truncated":False},
            "items":rows,"partial_reasons":dict(Counter(r["reason"] for r in rows if "reason" in r)),
            "historical_replay_exact":True,"historical_graph_promoted":False,"new_historical_edges":0,
            "functional_influence":"not_proven","design_coverage":"not_measured"}
