"""PR139: binary local values for a zero-prefixed mux of exact package parameters."""
from collections import Counter, defaultdict
from .array_dependencies import Unsupported
from .arithmetic_range_candidates import package_bounds
from .dynamic_conversion_candidates import at_pointer, require
from .enum_member_writes import SYMBOL
from .enum_word_mux_candidates import enum_guard, zeros
from .procedural_bit_copy_candidates import control_path
from .selection_composition_candidates import obj, kind, runtime, whole
from .shared_capture_preparation import _Preparation
from .state_conversion_candidates import literal_bits, corroborate
from .typed_layout import Types, identity

WORD="logic[5:0]"
PART="logic[4:0]"
MAX_ROWS=2000
MAX_VALUES=32768
MAX_WRITERS=20000


def matches(node,context):
    lhs,rhs=obj(node.get("left")),obj(node.get("right"))
    ops=rhs.get("operands")
    return (context=="AlwaysComb" and kind(lhs)=="NamedValue" and lhs.get("type")==WORD
            and kind(rhs)=="Concatenation" and isinstance(ops,list) and len(ops)==2
            and kind(ops[0])=="IntegerLiteral" and kind(ops[1])=="ConditionalOp"
            and obj(ops[1]).get("type")==PART
            and kind(obj(ops[1]).get("left"))==kind(obj(ops[1]).get("right"))=="NamedValue")


def package_value(expr,resolve,parameters,local_parameters):
    require(kind(expr)=="NamedValue" and expr.get("type")==PART and resolve(expr) is None,
            "unsupported_package_reference")
    token=expr.get("symbol")
    m=SYMBOL.fullmatch(token) if isinstance(token,str) else None
    require(m is not None,"malformed_package_symbol")
    addr,name=m.groups()
    require(addr not in local_parameters,"ambiguous_parameter_scope_identity")
    pkg,p=parameters.get(addr,(None,{}))
    require(pkg is not None and identity(p)==addr and p.get("name")==name
            and p.get("kind")=="Parameter" and p.get("type")==PART
            and p.get("isLocal") is True and p.get("isPort") is False
            and p.get("isBody") is True,"unproven_package_localparam_identity")
    init=obj(p.get("initializer"));leaf=obj(init.get("operand"))
    require(kind(init)=="Conversion" and init.get("type")==PART
            and kind(leaf)=="IntegerLiteral" and leaf.get("type")=="bit[4:0]",
            "unsupported_package_initializer")
    bits=literal_bits(leaf.get("value"),5,"bit")
    corroborate(leaf,5,"bit",bits);corroborate(init,5,"logic",bits)
    require(literal_bits(p.get("value"),5,"logic")==bits,"package_declaration_value_disagreement")
    corroborate(expr,5,"logic",bits)
    return {"package":pkg,"parameter":name,"value":sum(int(b)<<i for i,b in enumerate(bits)),
            "method":"direct_unsigned_literal_package_localparam"}


def expand(node,context,types,resolve,raw,declared,parameters,local_parameters):
    require(matches(node,context) and kind(node)=="Assignment" and node.get("isNonBlocking") is False
            and node.get("op") is None and node.get("timingControl") is None,
            "unsupported_constant_prefix_assignment")
    lhs,rhs=node["left"],node["right"]
    require(node.get("type")==rhs.get("type")==WORD,"prefix_result_type_disagreement")
    prefix,mux=rhs["operands"];runtime(rhs,mux)
    zeros(prefix,1,"bit","IntegerLiteral")
    dst=whole(lhs,WORD,resolve,raw,declared)
    require(dst["bits_lsb_first"]==list(range(6)),"target_coordinate_disagreement")
    cs=mux.get("conditions")
    require(isinstance(cs,list) and len(cs)==1 and isinstance(cs[0],dict) and set(cs[0])=={"expr"},
            "unsupported_conditional_shape")
    cond=obj(cs[0]["expr"])
    if kind(cond)=="NamedValue":
        ep=whole(cond,"logic",resolve,raw,declared)
        require(ep["bits_lsb_first"]==[0],"scalar_coordinate_disagreement")
        guard={"signal":ep["signal"],"width":1,"matched_encodings":[1],"kind":"scalar"}
    else:
        require(kind(cond)=="BinaryOp" and cond.get("op")=="Equality","unsupported_mux_guard")
        guard=enum_guard(cond,types,resolve,raw)
        require(guard["width"]==2 and len(guard["comparisons"])==1,"unsupported_enum_guard_width")
        guard["kind"]="enum_equality"
    require(guard["signal"]!=dst["signal"],"overlapping_guard_target")
    a=package_value(mux["left"],resolve,parameters,local_parameters)
    b=package_value(mux["right"],resolve,parameters,local_parameters)
    require(a["package"]==b["package"],"mixed_package_scope")
    table=[]
    for enc in range(1<<guard["width"]):
        take=enc in guard["matched_encodings"];v=(a if take else b)["value"]
        table.append({"guard_encoding":enc,"branch":"true" if take else "false",
                      "assigned_value":v,"bits_lsb_first":[(v>>i)&1 for i in range(6)]})
    return {"family":"zero_prefix_package_constant_mux","target":dst,"guard":guard,
            "control_coordinates":[{"signal":guard["signal"],"bit":i} for i in range(guard["width"])],
            "true_parameter":a,"false_parameter":b,"truth_table":table,
            "potential_pairs":0,"local_value_records":6*len(table),
            "model_domain":"defined_binary_inputs_only","observation":"rhs_at_assignment_evaluation_not_final_target",
            "guard_feasibility":"not_proven","priority":"not_proven","writer_completeness":"not_proven",
            "functional_influence":"not_proven","timing":"not_proven","permanent_constant":"not_inferred"}


def audit_constant_prefix_mux(ast,index,graph,*,_prepared=None):
    p=_Preparation(ast,index,graph) if _prepared is None else _prepared
    census,residual,replay,cap,resolver,raw,declared,inv,flat,edges=p.common(ast,index,graph)
    types=Types(ast)
    if types.truncated:raise ValueError("package_inventory_budget")
    params=package_bounds(ast)
    observed=defaultdict(list)
    for occ in census["items"]:
        node=at_pointer(ast,occ["ast_path"]);lhs=obj(node.get("left"))
        if kind(lhs)=="NamedValue" and occ["instance"] is not None:
            sig=resolver.resolve_exact(occ["instance"],lhs)
            if sig is not None:
                observed[sig].append({"ast_path":occ["ast_path"],"context":occ["context"],
                    "flat_assignment_id":occ["flat_assignment_id"],"rhs_kind":kind(node.get("right"))})
    if sum(map(len,observed.values()))>MAX_WRITERS:raise ValueError("prefix_writer_budget")
    rows=[];values=valuations=controls=0
    for occ in census["items"]:
        node=at_pointer(ast,occ["ast_path"])
        if not matches(node,occ["context"]):continue
        if len(rows)>=MAX_ROWS:raise ValueError("prefix_row_budget")
        row={k:occ[k] for k in ("ast_path","instance","context","source","historical_status","flat_assignment_id")}
        i=row["flat_assignment_id"]
        row.update(family="zero_prefix_package_constant_mux",coverage="partial",historical_residual=i in residual)
        try:
            require(i is not None and i in cap,"missing_exact_capture")
            original,owner,partial=cap[i]
            require(original is node and owner==row["instance"],"capture_identity_disagreement")
            require(i in residual,"outside_historical_residual_inventory")
            require(not partial and replay["items"][i].get("reason")=="unsupported_rhs_ConditionalOp",
                    "unsupported_historical_context")
            c=expand(node,row["context"],types,lambda e:resolver.resolve_exact(owner,e),raw,declared,params,inv[1])
            h=flat["items"][i];access=replay["items"][i]
            require(h["target"]==c["target"]["signal"] and access["target_selection"]=={"kind":"whole"},
                    "historical_target_selection_disagreement")
            require(h["coverage"]=="partial" and h["edge_count"]==0 and not edges[i]
                    and h["constant_target_bits"]==[],"historical_position_evidence_outside_scope")
            path=control_path(ast,row["ast_path"],require_inside=False)
            writers=observed[c["target"]["signal"]]
            require(sum(w["ast_path"]==row["ast_path"] for w in writers)==1,"missing_observed_writer_identity")
            c.update(control_path=path,historical_guards=access.get("guards",[]),
                     observed_whole_target_sites=writers,writer_observation_scope="exact_named_lhs_in_active_census_only")
        except Unsupported as exc:
            if "budget" in str(exc):raise
            row["reason"]=str(exc)
        else:
            values+=c["local_value_records"];valuations+=len(c["truth_table"]);controls+=len(c["control_coordinates"])
            if values+controls>MAX_VALUES:raise ValueError("prefix_coordinate_budget")
            row.update(coverage="constant_prefix_mux_candidates",candidate=c)
        rows.append(row)
    good=[r for r in rows if "candidate" in r]
    return {"schema_version":1,"scope":"bounded_statement_local_zero_prefix_package_mux",
            "counts":{"roots":len(rows),"supported":len(good),"partial":len(rows)-len(good),
                      "supported_residual":sum(r["historical_residual"] for r in good),
                      "potential_pairs":0,"local_value_records":values,"valuations":valuations,
                      "control_coordinates":controls,"truncated":False},
            "items":rows,"partial_reasons":dict(Counter(r["reason"] for r in rows if "reason" in r)),
            "historical_replay_exact":True,"historical_graph_promoted":False,"new_historical_edges":0,
            "functional_influence":"not_proven","design_coverage":"not_measured"}
