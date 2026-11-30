"""PR134: declaration-bound $high, scalar logic and word mux candidates.

Exact local forms only. The folded AST value corroborates the declaration;
it does not establish a bound. No time, reachability or graph promotion.
"""
from collections import Counter
from itertools import product
from .array_dependencies import Unsupported
from .constant_indices import integer_value
from .dynamic_conversion_candidates import at_pointer, require
from .selection_composition_candidates import obj, kind, runtime, whole, fixed_literal
from .state_conversion_candidates import literal_bits, corroborate
from .shared_capture_preparation import _Preparation

WORD="logic[31:0]"
MAX_ROWS=2000
MAX_COORDINATES=32768
MAX_TRUTH_ROWS=4096
MAX_DEPTH=8


def shape(e,depth=0):
    """Bounded syntactic dispatch; no semantic admission in this function."""
    if depth>MAX_DEPTH: return "?"
    e=obj(e);k=kind(e)
    if k=="NamedValue": return "n"
    if k=="ElementSelect":
        return "h" if kind(e.get("selector"))=="Call" else "b"
    if k=="RangeSelect": return "r" if kind(e.get("left"))=="Call" else "?"
    if k=="UnbasedUnsizedIntegerLiteral": return "z"
    if k=="UnaryOp" and e.get("op")=="BitwiseNot":
        return ("not",shape(e.get("operand"),depth+1))
    if k=="BinaryOp" and e.get("op") in ("BinaryAnd","BinaryOr","BinaryXor"):
        return (e["op"],shape(e.get("left"),depth+1),shape(e.get("right"),depth+1))
    if k=="ConditionalOp":
        cs=e.get("conditions")
        if isinstance(cs,list) and len(cs)==1:
            return ("mux",shape(obj(cs[0]).get("expr"),depth+1),
                    shape(e.get("left"),depth+1),shape(e.get("right"),depth+1))
    if k=="Concatenation":
        parts=e.get("operands")
        if isinstance(parts,list) and len(parts)==2:
            return ("cat",*(shape(p,depth+1) for p in parts))
    return "?"


AND="BinaryAnd"; OR="BinaryOr"; XOR="BinaryXor"
FAMILIES={
    (AND,"n",("not",(AND,"b",(XOR,"h","n")))):"high_scalar_logic",
    ("mux","n",(AND,(AND,(OR,("not","n"),"b"),"b"),(XOR,"h","n")),"n"):"high_scalar_mux",
    ("mux","n","n",("cat","n","r")):"high_word_mux",
    ("mux","n","z",("mux","n",("cat","n","r"),"n")):"high_word_zero_mux",
}


def family(node):
    if kind(node.get("left"))!="NamedValue": return None
    return FAMILIES.get(shape(node.get("right")))


def high_bound(base,call,resolve,raw,declared):
    ep=whole(base,WORD,resolve,raw,declared)
    require(ep["bits_lsb_first"]==list(range(32)),"high_declaration_layout")
    args=call.get("arguments") if isinstance(call,dict) else None
    require(kind(call)=="Call" and call.get("subroutine")=="$high"
            and call.get("type")=="integer" and isinstance(args,list) and len(args)==1,
            "unsupported_high_call")
    arg=whole(obj(args[0]),WORD,resolve,raw,declared)
    require(arg==ep and args[0].get("symbol")==base.get("symbol"),
            "high_argument_identity_disagreement")
    value=max(ep["bits_lsb_first"])
    require("constant" in call and integer_value(call["constant"])==value,
            "high_folded_disagreement")
    return ep,{"signal":ep["signal"],"query":"$high","declared_type":WORD,
               "dimension":1,"value":value,"evidence":"exact_declared_packed_range"}


def mux_parts(e,typ):
    cs=e.get("conditions")
    require(kind(e)=="ConditionalOp" and e.get("type")==typ and isinstance(cs,list)
            and len(cs)==1 and isinstance(cs[0],dict) and set(cs[0])=={"expr"},
            "unsupported_high_mux")
    runtime(e)
    return obj(cs[0]["expr"]),obj(e.get("left")),obj(e.get("right"))


def expand(node,context,resolve,raw,declared):
    f=family(node)
    require(f is not None and context=="continuous" and kind(node)=="Assignment"
            and node.get("isNonBlocking") is False and node.get("op") is None
            and node.get("timingControl") is None,"unsupported_high_assignment")
    typ=WORD if f in ("high_word_mux","high_word_zero_mux") else "logic"
    lhs,rhs=node["left"],node["right"]
    require(node.get("type")==lhs.get("type")==rhs.get("type")==typ,"high_result_type_disagreement")
    dst=whole(lhs,typ,resolve,raw,declared)
    require(dst["bits_lsb_first"]==list(range(32 if typ==WORD else 1)),"target_coordinate_disagreement")
    proofs=[]
    def ep(e,t):
        x=whole(e,t,resolve,raw,declared)
        require(x["signal"]!=dst["signal"],"self_target_not_supported")
        return x
    def coord(e):
        runtime(e)
        if kind(e)=="NamedValue":
            x=ep(e,"logic")
            require(x["bits_lsb_first"]==[0],"scalar_coordinate_disagreement")
            return (x["signal"],0)
        require(kind(e)=="ElementSelect" and e.get("type")=="logic","unsupported_scalar_leaf")
        base=obj(e.get("value"));selector=obj(e.get("selector"))
        if kind(selector)=="Call":
            x,p=high_bound(base,selector,resolve,raw,declared)
            require(x["signal"]!=dst["signal"],"self_target_not_supported")
            proofs.append(p);bit=p["value"]
        else:
            x=ep(base,"logic[1:0]")
            require(x["bits_lsb_first"]==[0,1],"opcode_coordinate_disagreement")
            bit=fixed_literal(selector,1)
        return (x["signal"],bit)
    def coordinate(c): return {"signal":c[0],"bit":c[1]}
    base={"family":f,"target":dst,"model_domain":"defined_binary_inputs_only",
          "functional_influence":"not_proven","guard_feasibility":"not_proven",
          "priority":"not_proven","timing":"not_proven","permanent_constant":"not_inferred"}
    if typ=="logic":
        coords=[]
        def parse(e,depth=0):
            require(depth<=MAX_DEPTH and e.get("type")=="logic","scalar_expression_type_or_depth")
            runtime(e);k=kind(e)
            if k in ("NamedValue","ElementSelect"):
                c=coord(e)
                require(c not in coords and len(coords)<7,"repeated_or_excess_scalar_coordinate")
                coords.append(c)
                return ("input",len(coords)-1)
            if k=="UnaryOp":
                require(e.get("op")=="BitwiseNot","unsupported_scalar_unary")
                return ("not",parse(obj(e.get("operand")),depth+1))
            if k=="BinaryOp":
                require(e.get("op") in (AND,OR,XOR),"unsupported_scalar_binary")
                return (e["op"],parse(obj(e.get("left")),depth+1),parse(obj(e.get("right")),depth+1))
            c,a,b=mux_parts(e,"logic")
            return ("mux",parse(c,depth+1),parse(a,depth+1),parse(b,depth+1))
        expr=parse(rhs)
        require(len(coords)==(4 if f=="high_scalar_logic" else 7) and len(proofs)==1,
                "scalar_domain_disagreement")
        def value(tree,levels):
            op,*args=tree
            if op=="input": return levels[args[0]]
            vals=[value(a,levels) for a in args]
            if op=="not":return 1-vals[0]
            if op==AND:return vals[0]&vals[1]
            if op==OR:return vals[0]|vals[1]
            if op==XOR:return vals[0]^vals[1]
            return vals[1] if vals[0] else vals[2]
        table=[{"levels":list(v),"value":value(expr,v)} for v in product((0,1),repeat=len(coords))]
        # Pairs are possible local dependencies, with exhaustive binary witness;
        # no claim about feasible valuations in the enclosing design.
        pairs=[]
        values={tuple(t["levels"]):t["value"] for t in table}
        for i,c in enumerate(coords):
            witness=next((v for v in values if v[i]==0 and
                values[v]!=values[v[:i]+(1,)+v[i+1:]]),None)
            if witness is not None:
                pairs.append({"source":c[0],"source_bit":c[1],"target":dst["signal"],
                              "target_bit":0,"witness_levels":list(witness)})
        return {**base,"high_proofs":proofs,"coordinates":[coordinate(c) for c in coords],
                "truth_table":table,"pairs":pairs,"potential_pairs":len(pairs),
                "local_values":0,"branches":[]}
    def word(e):
        x=ep(e,WORD)
        require(x["bits_lsb_first"]==list(range(32)),"word_coordinate_disagreement")
        return [(x["signal"],i) for i in range(32)]
    def concat(e):
        runtime(e)
        parts=e.get("operands")
        require(kind(e)=="Concatenation" and e.get("type")==WORD and isinstance(parts,list)
                and len(parts)==2,"unsupported_high_concat")
        scalar,part=map(obj,parts)
        require(kind(scalar)=="NamedValue","unsupported_concat_scalar")
        c=coord(scalar);runtime(part)
        require(kind(part)=="RangeSelect" and part.get("type")=="logic[31:1]"
                and part.get("selectionKind")=="Simple" and fixed_literal(obj(part.get("right")),31)==1,
                "unsupported_high_range")
        x,p=high_bound(obj(part.get("value")),obj(part.get("left")),resolve,raw,declared)
        require(x["signal"] not in (dst["signal"],c[0]),"overlap_high_concat")
        proofs.append(p)
        return [(x["signal"],i) for i in range(1,32)]+[c]
    guard,a,b=mux_parts(rhs,WORD)
    require(kind(guard)=="NamedValue","unsupported_word_guard")
    guards=[coord(guard)];branches=[]
    def branch(name,levels,vector):
        require(len(vector)==32 and all(v is None or v not in guards for v in vector),
                "word_branch_coordinate_disagreement")
        branches.append({"name":name,"guard_levels":levels,
            "pairs":[{"source":v[0],"source_bit":v[1],"target":dst["signal"],"target_bit":i}
                     for i,v in enumerate(vector) if v is not None],
            "local_values":[{"target":dst["signal"],"target_bit":i,"value":0}
                            for i,v in enumerate(vector) if v is None]})
    if f=="high_word_mux":
        x,y=word(a),concat(b)
        require(x[0][0]!=y[0][0],"word_mux_overlap")
        branch("load", [1],x);branch("shift",[0],y)
    else:
        require(kind(a)=="UnbasedUnsizedIntegerLiteral" and a.get("type")==WORD
                and literal_bits(a.get("value"),32,"logic")==["0"]*32,"unsupported_word_zero")
        corroborate(a,32,"logic",["0"]*32)
        g,c,d=mux_parts(b,WORD)
        require(kind(g)=="NamedValue","unsupported_word_guard")
        guards.append(coord(g))
        require(len(set(guards))==2,"repeated_word_guard")
        shifted,previous=concat(c),word(d)
        require(shifted[0][0]==previous[0][0],"word_previous_identity_disagreement")
        branch("zero",[1,None],[None]*32)
        branch("shift",[0,1],shifted);branch("previous",[0,0],previous)
    require(len(proofs)==1,"high_proof_count")
    return {**base,"high_proofs":proofs,"coordinates":[coordinate(c) for c in guards],
            "truth_table":[],"pairs":[],"branches":branches,
            "potential_pairs":sum(len(b["pairs"]) for b in branches),
            "local_values":sum(len(b["local_values"]) for b in branches)}


def audit_high_composition(ast,index,graph,*,_prepared=None):
    p=_Preparation(ast,index,graph) if _prepared is None else _prepared
    census,residual,replay,cap,resolver,raw,declared,_,flat,edges=p.common(ast,index,graph)
    rows=[];pairs=values=truth=0
    for occ in census["items"]:
        node=at_pointer(ast,occ["ast_path"]);f=family(node)
        if f is None:continue
        if len(rows)>=MAX_ROWS:raise ValueError("high_composition_row_budget")
        row={k:occ[k] for k in ("ast_path","instance","context","source","historical_status","flat_assignment_id")}
        i=row["flat_assignment_id"]
        row.update(family=f,coverage="partial",historical_residual=i in residual)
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
            pairs+=c["potential_pairs"];values+=c["local_values"];truth+=len(c["truth_table"])
            if pairs+values>MAX_COORDINATES or truth>MAX_TRUTH_ROWS:raise ValueError("high_composition_budget")
            row.update(coverage="high_composition_candidates",candidate=c)
        rows.append(row)
    good=[r for r in rows if "candidate" in r]
    return {"schema_version":1,"scope":"bounded_declaration_high_composition",
            "counts":{"roots":len(rows),"supported":len(good),"partial":len(rows)-len(good),
                      "supported_residual":sum(r["historical_residual"] for r in good),
                      "supported_by_family":dict(Counter(r["family"] for r in good)),
                      "potential_pairs":pairs,"local_values":values,"truth_rows":truth,"truncated":False},
            "items":rows,"partial_reasons":dict(Counter(r["reason"] for r in rows if "reason" in r)),
            "historical_replay_exact":True,"historical_graph_promoted":False,"new_historical_edges":0,
            "functional_influence":"not_proven","design_coverage":"not_measured"}
