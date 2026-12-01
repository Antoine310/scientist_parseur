"""PR144: configuration-specific two-lane packed FIFO read candidate.

Separate from historical parameter mux and dynamic selection producers.
Only statement-local binary representation; no occupancy, timing or bypass
behavior in another configuration is inferred.
"""
from collections import Counter
from .array_dependencies import Unsupported,layout
from .constant_indices import evaluate,integer_value
from .dynamic_conversion_candidates import at_pointer,require
from .selection_composition_candidates import obj,kind,runtime,whole
from .scalar_control_candidates import condition_expr
from .typed_layout import identity
from .enum_member_writes import SYMBOL
from .procedural_bit_copy_candidates import control_path
from .walker_exclusion_audit import ancestors
from .shared_capture_preparation import _Preparation

WORD="logic[31:0]"
BANK="logic[1:0][31:0]"
SELECTOR="logic[0:0]"
UNSIGNED="int unsigned"
SIGNED="logic signed[31:0]"
FAMILY="depth_two_packed_fifo_read"
MAX_ROWS=2000
MAX_RECORDS=32768


def matches(node):
    l,r=obj(node.get("left")),obj(node.get("right"))
    alt=obj(r.get("right"));bank=obj(alt.get("value"));sel=obj(alt.get("selector"))
    return (kind(l)=="NamedValue" and l.get("type")==WORD and kind(r)=="ConditionalOp"
            and kind(r.get("left"))=="NamedValue" and kind(alt)=="ElementSelect"
            and kind(bank)=="NamedValue" and bank.get("type")==BANK
            and kind(sel)=="NamedValue" and sel.get("type")==SELECTOR)


def reference(expr,owner,resolver,inv,typ,roles):
    parents,parameters=inv
    require(owner in parents and kind(expr)=="NamedValue" and expr.get("type")==typ
            and resolver(owner,expr) is None,"unsupported_fifo_parameter_reference")
    symbol=expr.get("symbol");m=SYMBOL.fullmatch(symbol) if isinstance(symbol,str) else None
    require(m is not None,"malformed_fifo_parameter_symbol")
    addr,name=m.groups();actual,p=parameters.get(addr,(None,{}))
    require(actual==owner and kind(p)=="Parameter" and identity(p)==addr
            and p.get("name")==name and p.get("type")==typ
            and all(p.get(k) is v for k,v in zip(("isPort","isLocal","isBody"),roles)),
            "unproven_fifo_parameter_identity")
    return addr,name,p


def literal_conversion(expr,typ,value):
    leaf=obj(expr.get("operand"))
    require(kind(expr)=="Conversion" and expr.get("type")==typ
            and kind(leaf)=="IntegerLiteral" and leaf.get("type")=="int"
            and evaluate(expr,{})==value,"fifo_literal_conversion_disagreement")


def depth_receipt(expr,owner,resolver,inv):
    # The observed child port is unsigned int, the parent terminal is a
    # signed logic[31:0] direct localparam. Prove the positive value before
    # the width-preserving conversion, not from the cached constant alone.
    parents,_=inv
    parent=parents.get(owner)
    require(isinstance(parent,str) and parent in parents and parent!=owner,
            "missing_fifo_parameter_parent")
    addr,name,p=reference(expr,owner,resolver,inv,UNSIGNED,(True,False,False))
    init=obj(p.get("initializer"))
    require(kind(init)=="Conversion" and init.get("type")==UNSIGNED,
            "unsupported_fifo_depth_conversion")
    ref=obj(init.get("operand"))
    pa,pn,decl=reference(ref,parent,resolver,inv,SIGNED,(False,True,True))
    require(pa!=addr,"overlapping_fifo_parameter_identity")
    terminal=obj(decl.get("initializer"))
    literal_conversion(terminal,SIGNED,2)
    require(integer_value(decl.get("value"))==2 and integer_value(p.get("value"))==2
            and evaluate(ref,{pa:(pn,2)})==evaluate(init,{pa:(pn,2)})==2
            and evaluate(expr,{addr:(name,2)})==2,
            "fifo_depth_value_or_tag_disagreement")
    return {"value":2,"width":32,"conversion":"nonnegative_signed_to_unsigned_same_width",
            "chain":[{"instance":owner,"parameter":name,"type":UNSIGNED,
                      "method":"immediate_parent_reference_through_conversion"},
                     {"instance":parent,"parameter":pn,"type":SIGNED,
                      "method":"direct_typed_literal_localparam"}]}


def expand(node,context,owner,resolver,raw,declared,inv):
    require(matches(node) and kind(node)=="Assignment" and context=="AlwaysComb"
            and node.get("isNonBlocking") is False and node.get("op") is None
            and node.get("timingControl") is None,"unsupported_fifo_read_assignment")
    lhs,rhs=node["left"],node["right"]
    require(node.get("type")==lhs.get("type")==rhs.get("type")==WORD,
            "fifo_result_type_disagreement")
    runtime(rhs)
    c=condition_expr(rhs)
    require(kind(c)=="BinaryOp" and c.get("op")=="Equality" and c.get("type")=="bit",
            "unsupported_fifo_depth_comparison")
    proof=depth_receipt(obj(c.get("left")),owner,resolver,inv)
    literal_conversion(obj(c.get("right")),UNSIGNED,0)
    if "constant" in c:
        require(integer_value(c["constant"])==0,"fifo_comparison_tag_disagreement")
    resolve=lambda e:resolver(owner,e)
    dst=whole(lhs,WORD,resolve,raw,declared)
    bypass=whole(obj(rhs.get("left")),WORD,resolve,raw,declared)
    alt=obj(rhs.get("right"));bank=obj(alt.get("value"))
    runtime(alt,bank)
    require(kind(alt)=="ElementSelect" and alt.get("type")==WORD
            and kind(bank)=="NamedValue" and bank.get("type")==BANK,
            "unsupported_fifo_bank_read")
    bs=resolve(bank)
    require(bs is not None and raw.get(bs)==BANK and declared.get(bs)==layout(BANK),
            "fifo_bank_identity_or_layout_disagreement")
    sel=whole(obj(alt.get("selector")),SELECTOR,resolve,raw,declared)
    require(len({dst["signal"],bypass["signal"],bs,sel["signal"]})==4,
            "overlapping_fifo_endpoint_identity")
    require(dst["bits_lsb_first"]==bypass["bits_lsb_first"]==list(range(32))
            and sel["bits_lsb_first"]==[0],"fifo_coordinate_disagreement")
    choices=[{"selector_value":i,"source_packed_indices":[i],
              "pairs":[{"source":bs,"source_packed_indices":[i],"source_bit":j,
                        "target":dst["signal"],"target_bit":j,"role":"positional"}
                       for j in range(32)]} for i in range(2)]
    return {"family":FAMILY,"target":dst,"configuration":proof,"comparison_result":0,
            "selected_branch":"packed_memory_read",
            "inactive_bypass":{"endpoint":bypass,"active_pairs":0},
            "bank":{"signal":bs,"type":BANK,"declared_shape":[2,32]},
            "selector":sel,"choices":choices,"potential_pairs":64,"local_value_records":0,
            "truth_rows":2,"control_coordinates":[{"signal":sel["signal"],"bit":0}],
            "out_of_range_binary_selector":False,"model_domain":"defined_binary_inputs_only",
            "observation":"rhs_at_assignment_evaluation_not_final_target",
            "functional_influence":"not_proven","guard_feasibility":"not_proven",
            "priority":"not_proven","timing":"not_proven","writer_completeness":"not_proven",
            "fifo_state_or_occupancy":"not_proven","permanent_constant":"not_inferred"}


def audit_fifo_read(ast,index,graph,*,_prepared=None):
    p=_Preparation(ast,index,graph) if _prepared is None else _prepared
    census,residual,replay,cap,resolver,raw,declared,inv,flat,edges=p.common(ast,index,graph)
    rows=[];cost=0
    for occ in census["items"]:
        n=at_pointer(ast,occ["ast_path"])
        if not matches(n):continue
        if len(rows)>=MAX_ROWS:raise ValueError("fifo_read_row_budget")
        row={k:occ[k] for k in ("ast_path","instance","context","source","historical_status","flat_assignment_id")}
        i=row["flat_assignment_id"];row.update(family=FAMILY,coverage="partial",historical_residual=i in residual)
        try:
            require(i is not None and i in cap,"missing_exact_capture")
            original,owner,partial=cap[i]
            require(original is n and owner==row["instance"],"capture_identity_disagreement")
            require(not partial and i in residual,"outside_exact_residual_scope")
            c=expand(n,row["context"],owner,resolver.resolve_exact,raw,declared,inv)
            chain=ancestors(ast,row["ast_path"])
            last=[j for j,(_,x) in enumerate(chain) if kind(x)=="Instance"]
            require(bool(last) and not any(kind(x) in ("GenerateBlock","GenerateBlockArray","Scope")
                    for _,x in chain[last[-1]+1:]),"unsupported_fifo_lexical_scope")
            path=control_path(ast,row["ast_path"],require_inside=False)
            require(not path["controls"],"unsupported_fifo_control_path")
            c["control_path"]=path
            h=flat["items"][i];a=replay["items"][i]
            require(h["target"]==a["target"]==c["target"]["signal"] and a["target_selection"]=={"kind":"whole"}
                    and h["coverage"]=="partial" and h["edge_count"]==0 and not edges[i]
                    and h["constant_target_bits"]==[] and h.get("reason")=="partial_bit_access"
                    and a.get("reason")=="unsupported_rhs_ConditionalOp"
                    and not a.get("events") and not a.get("guards")
                    and not h.get("events") and not h.get("guards"),"historical_fifo_evidence_disagreement")
        except Unsupported as exc:
            if "budget" in str(exc):raise
            row["reason"]=str(exc)
        else:
            cost+=c["potential_pairs"]+c["truth_rows"]+len(c["control_coordinates"])
            if cost>MAX_RECORDS:raise ValueError("fifo_read_coordinate_budget")
            row.update(coverage="fifo_read_candidates",candidate=c)
        rows.append(row)
    good=[r for r in rows if "candidate" in r]
    counts={"roots":len(rows),"supported":len(good),"partial":len(rows)-len(good),
            "supported_residual":sum(r["historical_residual"] for r in good),"truncated":False}
    for key in ("potential_pairs","local_value_records","truth_rows"):
        counts[key]=sum(r["candidate"][key] for r in good)
    counts["control_coordinates"]=sum(len(r["candidate"]["control_coordinates"]) for r in good)
    return {"schema_version":1,"scope":"bounded_depth_two_packed_fifo_read","counts":counts,
            "items":rows,"partial_reasons":dict(Counter(r["reason"] for r in rows if "reason" in r)),
            "historical_replay_exact":True,"historical_graph_promoted":False,"new_historical_edges":0,
            "functional_influence":"not_proven","design_coverage":"not_measured"}
