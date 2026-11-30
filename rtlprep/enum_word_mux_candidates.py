"""PR133: narrow binary word muxes with exact package enum comparisons.

Branches retain disjoint local predicate paths and positional candidates.
No reachability, permanent constants, global priority or graph promotion.
"""
from collections import Counter
from .array_dependencies import Unsupported
from .addition_candidates import endpoint
from .constant_indices import evaluate
from .bit_width_literals import literal_width
from .dynamic_conversion_candidates import at_pointer, require
from .enum_conversion_candidates import enum_definition, enum_table, corroborate
from .selection_composition_candidates import obj, kind, runtime, whole
from .state_conversion_candidates import literal_bits, corroborate as corroborate_bits
from .shared_capture_preparation import _Preparation
from .typed_layout import Types, TOKEN

WORD="logic[31:0]"
MAX_ROWS=2000
MAX_COORDINATES=32768
MAX_GUARD_DEPTH=4
MAX_COMPARE=4


def condition(e):
    cs=e.get("conditions")
    require(kind(e)=="ConditionalOp" and e.get("type")==WORD
            and isinstance(cs,list) and len(cs)==1 and isinstance(cs[0],dict)
            and set(cs[0])=={"expr"},"unsupported_conditional_shape")
    runtime(e)
    return obj(cs[0]["expr"])


def has_enum_guard(e,depth=0):
    if depth>MAX_GUARD_DEPTH: return False
    if kind(e)!="BinaryOp": return False
    if e.get("op")=="Equality":
        return any(isinstance(obj(e.get(k)).get("type"),str) and
                   TOKEN.fullmatch(obj(e.get(k))["type"]) for k in ("left","right"))
    return e.get("op")=="LogicalOr" and any(has_enum_guard(obj(e.get(k)),depth+1) for k in ("left","right"))


def family(node):
    lhs,rhs=obj(node.get("left")),obj(node.get("right"))
    if kind(lhs)!="NamedValue" or lhs.get("type")!=WORD or kind(rhs)!="ConditionalOp": return None
    cs=rhs.get("conditions")
    if not isinstance(cs,list) or len(cs)!=1 or not has_enum_guard(obj(obj(cs[0]).get("expr"))): return None
    a,b=kind(rhs.get("left")),kind(rhs.get("right"))
    return {("NamedValue","ConditionalOp"):"enum_then_scalar_concat",
            ("Concatenation","UnbasedUnsizedIntegerLiteral"):"enum_zero_prefix_mux",
            ("NamedValue","Replication"):"enum_word_or_replicated_bit"}.get((a,b))


def enum_guard(e,types,resolve,raw):
    leaves=[]
    def visit(n,depth):
        require(depth<=MAX_GUARD_DEPTH and kind(n)=="BinaryOp" and n.get("type")=="logic",
                "unsupported_enum_guard")
        runtime(n)
        if n.get("op")=="LogicalOr":
            visit(obj(n.get("left")),depth+1);visit(obj(n.get("right")),depth+1)
            return
        require(n.get("op")=="Equality" and len(leaves)<MAX_COMPARE,"unsupported_enum_comparison")
        a,b=obj(n.get("left")),obj(n.get("right"))
        require(kind(a)==kind(b)=="NamedValue","unsupported_enum_operands")
        runtime(a)
        ea,eb=enum_definition(a.get("type"),types),enum_definition(b.get("type"),types)
        require(ea is not None and eb is not None and ea[0]==eb[0],"enum_identity_disagreement")
        token,definition=ea
        canonical,width,table=enum_table(definition)
        signal=resolve(a)
        require(signal is not None and raw.get(signal)==a.get("type") and types.resolve(a["type"])==canonical
                and types.resolve(b["type"])==canonical and resolve(b) is None and b.get("symbol") in table,
                "unproven_enum_comparison_identity")
        name,code,method=table[b["symbol"]]
        corroborate(b,code,width)
        leaves.append((signal,token.split(" ",1)[1],width,name,code,method))
    visit(e,0)
    require(bool(leaves) and len({x[:3] for x in leaves})==1 and len({x[4] for x in leaves})==len(leaves),
            "mixed_or_duplicate_enum_comparisons")
    signal,typ,width=leaves[0][:3]
    return {"signal":signal,"enum_type":typ,"width":width,
            "comparisons":[{"name":x[3],"value":x[4],"encoding_method":x[5]} for x in leaves],
            "matched_encodings":sorted(x[4] for x in leaves),
            "comparison":"equals_any","domain":"all_defined_binary_encodings","reachability":"not_proven"}


def selected(expr,hi,lo,resolve,raw,declared):
    require(kind(expr)=="RangeSelect" and expr.get("selectionKind")=="Simple"
            and kind(expr.get("value"))=="NamedValue" and obj(expr.get("value")).get("type")==WORD
            and expr.get("type")==f"logic[{hi}:{lo}]","unsupported_fixed_range")
    runtime(expr,expr["value"])
    for key,v in (("left",hi),("right",lo)):
        n=obj(expr.get(key))
        require(kind(n)=="IntegerLiteral" and n.get("type")=="int" and literal_width(n)==32
                and evaluate(n,{})==v,"range_literal_disagreement")
    ep=endpoint(expr,resolve,raw,declared)
    require(ep["outer_packed_indices"]==[] and ep["bits_lsb_first"]==list(range(lo,hi+1)),
            "range_coordinate_disagreement")
    return ep


def zeros(expr,width,domain,literal_kind):
    require(kind(expr)==literal_kind and expr.get("type")==f"{domain}[{width-1}:0]","zero_type_disagreement")
    bits=literal_bits(expr.get("value"),width,domain)
    require(bits==["0"]*width,"nonzero_branch_literal")
    corroborate_bits(expr,width,domain,bits)


def concat_parts(expr):
    require(kind(expr)=="Concatenation" and expr.get("type")==WORD
            and isinstance(expr.get("operands"),list) and len(expr["operands"])==2,"unsupported_word_concat")
    runtime(expr)
    return list(map(obj,expr["operands"]))


def expand(node,context,types,resolve,raw,declared):
    f=family(node)
    require(f is not None and context=="continuous" and kind(node)=="Assignment"
            and node.get("type")==WORD and node.get("isNonBlocking") is False
            and node.get("op") is None and node.get("timingControl") is None,"unsupported_enum_mux_assignment")
    lhs,rhs=node["left"],node["right"]
    dst=whole(lhs,WORD,resolve,raw,declared)
    require(dst["bits_lsb_first"]==list(range(32)),"target_coordinate_disagreement")
    guard=enum_guard(condition(rhs),types,resolve,raw)
    a,b=obj(rhs.get("left")),obj(rhs.get("right"))
    scalar=None
    branches=[]
    def leaf(ep):
        require(ep["signal"] not in (dst["signal"],guard["signal"],scalar),"overlapping_endpoint_identity")
        return [{"source":ep["signal"],"source_bit":bit} for bit in ep["bits_lsb_first"]]
    def word(e):
        return leaf(whole(e,WORD,resolve,raw,declared))
    def branch(name,enum_matches,scalar_level,values):
        require(len(values)==32,"branch_width_disagreement")
        branches.append({"name":name,"enum_matches":enum_matches,"scalar_level":scalar_level,
            "pairs":[{**x,"target":dst["signal"],"target_bit":i} for i,x in enumerate(values) if "source" in x],
            "local_values":[{"target":dst["signal"],"target_bit":i,"value":x["value"]} for i,x in enumerate(values) if "value" in x]})
    if f=="enum_then_scalar_concat":
        require(len(guard["comparisons"])==1,"unsupported_nested_enum_guard")
        cond=condition(b)
        s=whole(cond,"logic",resolve,raw,declared)
        scalar=s["signal"]
        require(s["bits_lsb_first"]==[0] and scalar not in (dst["signal"],guard["signal"]),"scalar_identity_disagreement")
        upper,lower=concat_parts(obj(b.get("left")))
        low=selected(lower,31,16,resolve,raw,declared)
        high=selected(upper,15,0,resolve,raw,declared)
        alt=whole(obj(b.get("right")),WORD,resolve,raw,declared)
        require(low["signal"]==alt["signal"] and high["signal"]!=low["signal"],"unsupported_nested_concat_sources")
        branch("enum_true",True,None,word(a))
        branch("enum_false_scalar_true",False,1,leaf(low)+leaf(high))
        branch("enum_false_scalar_false",False,0,leaf(alt))
    elif f=="enum_zero_prefix_mux":
        prefix,part=concat_parts(a)
        zeros(prefix,1,"bit","IntegerLiteral")
        zeros(b,32,"logic","UnbasedUnsizedIntegerLiteral")
        branch("enum_true",True,None,leaf(selected(part,31,1,resolve,raw,declared))+[{"value":0}])
        branch("enum_false",False,None,[{"value":0}]*32)
    else:
        require(len(guard["comparisons"])==1,"unsupported_replication_enum_guard")
        require(b.get("type")==WORD,"replication_type_disagreement")
        runtime(b)
        count=obj(b.get("count"));c=obj(b.get("concat"))
        require(kind(count)=="IntegerLiteral" and count.get("type")=="int" and literal_width(count)==32
                and evaluate(count,{})==32 and kind(c)=="Concatenation" and c.get("type")=="logic[0:0]"
                and isinstance(c.get("operands"),list) and len(c["operands"])==1,"unsupported_scalar_replication")
        runtime(c)
        bit=whole(obj(c["operands"][0]),"logic",resolve,raw,declared)
        branch("enum_true",True,None,word(a))
        branch("enum_false",False,None,leaf(bit)*32)
    return {"family":f,"target":dst,"enum_guard":guard,"scalar_guard":scalar,"branches":branches,
            "potential_pairs":sum(len(b["pairs"]) for b in branches),
            "local_values":sum(len(b["local_values"]) for b in branches),
            "model_domain":"defined_binary_inputs_only","guard_feasibility":"not_proven",
            "functional_influence":"not_proven","priority":"not_proven","timing":"not_proven",
            "permanent_constant":"not_inferred"}


def audit_enum_word_mux(ast,index,graph,*,_prepared=None):
    p=_Preparation(ast,index,graph) if _prepared is None else _prepared
    census,residual,replay,cap,resolver,raw,declared,_,flat,edges=p.common(ast,index,graph)
    types=Types(ast)
    if types.truncated: raise ValueError("package_inventory_budget")
    rows=[];pairs=values=0
    for occ in census["items"]:
        node=at_pointer(ast,occ["ast_path"]);f=family(node)
        if f is None: continue
        if len(rows)>=MAX_ROWS: raise ValueError("enum_word_mux_row_budget")
        row={k:occ[k] for k in ("ast_path","instance","context","source","historical_status","flat_assignment_id")}
        i=row["flat_assignment_id"]
        row.update(family=f,coverage="partial",historical_residual=i in residual)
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
            if "budget" in str(exc): raise
            row["reason"]=str(exc)
        else:
            pairs+=c["potential_pairs"];values+=c["local_values"]
            if pairs+values>MAX_COORDINATES: raise ValueError("enum_word_mux_coordinate_budget")
            row.update(coverage="enum_word_mux_candidates",candidate=c)
        rows.append(row)
    good=[r for r in rows if "candidate" in r]
    return {"schema_version":1,"scope":"bounded_enum_word_mux",
            "counts":{"roots":len(rows),"supported":len(good),"partial":len(rows)-len(good),
                      "supported_residual":sum(r["historical_residual"] for r in good),
                      "supported_by_family":dict(Counter(r["family"] for r in good)),
                      "potential_pairs":pairs,"local_values":values,"truncated":False},
            "items":rows,"partial_reasons":dict(Counter(r["reason"] for r in rows if "reason" in r)),
            "historical_replay_exact":True,"historical_graph_promoted":False,"new_historical_edges":0,
            "functional_influence":"not_proven","design_coverage":"not_measured"}
