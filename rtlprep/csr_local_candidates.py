"""PR142: four disjoint CSR local projection families, no historical promotion.

Configuration-specific parameter receipts and binary representation only.
No CSR authorization, enum reachability, final writer, timing or equivalence claim.
"""
from collections import Counter
from .array_dependencies import Unsupported,layout
from .dynamic_conversion_candidates import at_pointer,require
from .selection_composition_candidates import obj,kind,runtime,whole,fixed_literal
from .signed_word_mux_candidates import concat
from .enum_word_mux_candidates import enum_guard,zeros,selected
from .enum_conversion_candidates import enum_table,initializer,literal,corroborate
from .enum_member_writes import enum_for,SYMBOL
from .packed_members import fields,token,observed_members
from .parameter_mux_candidates import PARAM_TYPE,parameter_chain
from .scalar_control_candidates import condition_expr,signed_literal,tag
from .arithmetic_range_candidates import package_bounds
from .constant_indices import evaluate,integer_value
from .typed_layout import Types,identity
from .procedural_bit_copy_candidates import control_path
from .shared_capture_preparation import _Preparation

WORD="logic[31:0]"
BANK="logic[31:0][63:0]"
ENC="logic[11:0]"
MAX_ROWS=2000
MAX_RECORDS=32768
MAX_ENUM_MEMBERS=256
FAMILIES=("status_concat","counter_high_word","privilege_zero_mux","csr_enum_cast_mux")


def family(n):
    l,r=obj(n.get("left")),obj(n.get("right"))
    if kind(l)!="NamedValue":return None
    a,b=obj(r.get("left")),obj(r.get("right"))
    cs=r.get("conditions");c=obj(obj(cs[0]).get("expr")) if isinstance(cs,list) and len(cs)==1 else {}
    parts=r.get("operands")
    if kind(r)=="Concatenation" and l.get("type")==WORD and isinstance(parts,list) and len(parts)==13 and kind(parts[0])=="ConditionalOp":
        return FAMILIES[0]
    if kind(r)=="ConditionalOp" and kind(a)=="RangeSelect" and kind(a.get("value"))=="ElementSelect" and obj(obj(a.get("value")).get("value")).get("type")==BANK:
        return FAMILIES[1]
    bp=b.get("operands")
    if kind(r)=="ConditionalOp" and kind(c)=="UnaryOp" and c.get("op")=="LogicalNot" and kind(a)=="Conversion" and kind(b)=="Concatenation" and isinstance(bp,list) and len(bp)==2 and obj(bp[0]).get("type")=="bit[29:0]":
        return FAMILIES[2]
    op=obj(r.get("operand"))
    if kind(r)=="Conversion" and kind(op)=="ConditionalOp" and op.get("type")==ENC and kind(op.get("left"))=="RangeSelect":
        return FAMILIES[3]
    return None


def binary_enum(raw_type,types,width):
    e=enum_for(raw_type,types)
    require(e is not None,"unproven_exact_enum_alias")
    enum_token,enum=e
    base=f"logic[{width-1}:0]"
    require(types.resolve(raw_type)==enum.get("baseType")==base,"enum_base_disagreement")
    if width==2:
        _,_,table=enum_table(enum)
        require(len(table)==4,"incomplete_two_bit_enum")
        return enum_token,table
    require(width==12,"unsupported_enum_width")
    entries=enum.get("members")
    require(isinstance(entries,list) and bool(entries),"missing_enum_members")
    require(len(entries)<=MAX_ENUM_MEMBERS,"csr_enum_member_budget")
    # Independent bounded 12-bit extension, not a widening of PR117.
    table={};addresses=set();names=set();values=set()
    for entry in entries:
        require(kind(entry)=="EnumValue","malformed_enum_member")
        addr=identity(entry);name=entry.get("name")
        require(addr is not None and isinstance(name,str) and SYMBOL.fullmatch(addr+" "+name)
                and addr not in addresses and name not in names,"ambiguous_enum_member")
        init=obj(entry.get("initializer"));leaf=obj(init.get("operand"))
        require(kind(init)=="Conversion" and init.get("type")==base and kind(leaf)=="IntegerLiteral"
                and leaf.get("type")=="bit[11:0]","unsupported_csr_enum_initializer")
        v=initializer(init)
        require(literal(entry.get("value"),12)==v and v not in values,"csr_enum_encoding_disagreement")
        table[addr+" "+name]=(name,v,"explicit_unsigned_initializer")
        addresses.add(addr);names.add(name);values.add(v)
    return enum_token,table


def enum_endpoint(expr,types,width,resolve,raw):
    runtime(expr)
    require(kind(expr)=="NamedValue","unsupported_enum_endpoint")
    typ=expr.get("type");et,table=binary_enum(typ,types,width)
    sig=resolve(expr)
    require(sig is not None and raw.get(sig)==typ,"enum_endpoint_identity_disagreement")
    return {"signal":sig,"type":typ.split(" ",1)[1],"canonical_type":f"logic[{width-1}:0]",
            "bits_lsb_first":list(range(width)),"declared_encodings":sorted(x[1] for x in table.values())}


def enum_constant(expr,typ,types,resolve,expected):
    et,table=binary_enum(typ,types,2)
    require(kind(expr)=="NamedValue" and expr.get("type")==et and resolve(expr) is None
            and expr.get("symbol") in table,"unproven_exact_enum_constant")
    name,v,_=table[expr["symbol"]]
    require(v==expected,"enum_constant_value_disagreement")
    corroborate(expr,v,2)
    return {"type":et.split(" ",1)[1],"name":name,"value":v}


def typed_literal(expr,width,v):
    require(kind(expr)=="Conversion" and expr.get("type")==f"logic[{width-1}:0]",
            "unsupported_typed_literal")
    leaf=obj(expr.get("operand"))
    require(kind(leaf)=="IntegerLiteral" and leaf.get("type")==f"bit[{width-1}:0]"
            and literal(leaf.get("value"),width)==v,"typed_literal_disagreement")
    corroborate(leaf,v,width);corroborate(expr,v,width)


def port_value(expr,owner,resolver,inv,expected):
    v,chain=parameter_chain(expr,owner,resolver,inv)
    require(v==expected,"configuration_outside_observed_scope")
    return {"value":v,"chain":chain}


def status_guard(expr,owner,resolver,inv):
    require(kind(expr)=="BinaryOp" and expr.get("op")=="LogicalAnd" and expr.get("type")=="logic",
            "unsupported_status_parameter_guard")
    out=[];symbols=set()
    for child,value in ((obj(expr.get("left")),1),(obj(expr.get("right")),0)):
        require(kind(child)=="BinaryOp" and child.get("op")=="Equality" and child.get("type")=="logic"
                and signed_literal(obj(child.get("right")))==value,"unsupported_status_parameter_test")
        ref=obj(child.get("left"));p=port_value(ref,owner,resolver,inv,0)
        symbols.add(ref.get("symbol"));tag(child,int(value==0))
        out.append({"parameter":p,"compared_to":value,"result":int(value==0)})
    require(len(symbols)==2,"overlapping_parameter_identity")
    tag(expr,0)
    return out


def package_width(expr,owner,resolver,inv,pkg):
    require(kind(expr)=="NamedValue" and expr.get("type")==PARAM_TYPE and resolver(owner,expr) is None,
            "unsupported_counter_width_reference")
    symbol=expr.get("symbol");m=SYMBOL.fullmatch(symbol) if isinstance(symbol,str) else None
    require(m is not None,"malformed_counter_width_reference")
    addr,name=m.groups();pname,p=pkg.get(addr,(None,{}))
    require(addr not in inv[1] and pname is not None and identity(p)==addr and p.get("name")==name
            and p.get("type")==PARAM_TYPE and p.get("isLocal") is True
            and p.get("isPort") is False and p.get("isBody") is True,
            "unproven_counter_width_declaration")
    init=obj(p.get("initializer"));leaf=obj(init.get("operand"))
    require(kind(init)=="Conversion" and init.get("type")==PARAM_TYPE and kind(leaf)=="IntegerLiteral"
            and leaf.get("type")=="int" and evaluate(init,{})==64 and integer_value(p.get("value"))==64
            and evaluate(expr,{addr:(name,64)})==64,"counter_width_disagreement")
    return {"package":pname,"parameter":name,"value":64,"reference_instance":owner}


def pair(src,sbit,dst,dbit,indices=None):
    return {"source":src,"source_bit":sbit,"target":dst,"target_bit":dbit,
            "source_packed_indices":indices or [],"role":"positional"}


def zero_records(dst,bits):
    return [{"target":dst,"target_bit":i,"value":0} for i in bits]


def status(n,dst,owner,types,resolver,raw,declared,inv,obs):
    resolve=lambda e:resolver(owner,e)
    r=n["right"];parts=concat(r,WORD,13)
    # Exact concatenation width and order; not a general struct expression evaluator.
    sd,zero13,mprv,zero2,fs,mpp,zero3,mpie,zero2b,upie,mie,zero2c,uie=parts
    for e,w in ((zero13,13),(zero2,2),(zero3,3),(zero2b,2),(zero2c,2)):
        zeros(e,w,"bit","IntegerLiteral")
    require(kind(sd)==kind(fs)=="ConditionalOp" and sd.get("type")=="logic[0:0]",
            "unsupported_status_conditional_shape")
    p1=status_guard(condition_expr(sd),owner,resolver,inv)
    p2=status_guard(condition_expr(fs),owner,resolver,inv)
    require(p1==p2,"status_parameter_guard_disagreement")
    inner=obj(sd.get("left"))
    require(kind(inner)=="ConditionalOp" and inner.get("type")=="logic[0:0]","unsupported_dirty_conditional")
    g=enum_guard(condition_expr(inner),types,resolve,raw)
    require(g["width"]==2 and g["matched_encodings"]==[3] and len(g["comparisons"])==1,"unsupported_dirty_enum")
    typed_literal(obj(inner.get("left")),1,1);typed_literal(obj(inner.get("right")),1,0)
    typed_literal(obj(sd.get("right")),1,0);corroborate(sd,0,1)
    f=enum_endpoint(obj(fs.get("left")),types,2,resolve,raw)
    require(fs.get("type")==obj(fs.get("left")).get("type") and f["signal"]==g["signal"]
            and obj(condition_expr(inner).get("left")).get("symbol")==obj(fs.get("left")).get("symbol"),
            "status_fs_identity_disagreement")
    off=enum_constant(obj(fs.get("right")),fs["type"],types,resolve,0);corroborate(fs,0,2)
    base=obj(mprv.get("value"));runtime(base)
    require(kind(base)=="NamedValue","unsupported_status_member_base")
    sig=resolve(base);typ=base.get("type")
    require(sig is not None and raw.get(sig)==typ and sig!=dst and f["signal"] not in (sig,dst),
            "status_struct_identity_disagreement")
    state,layout_fields=fields(typ,types)
    require(state=="logic" and len(layout_fields)==6 and sum(len(x[1]) for x in layout_fields.values())==7,
            "unsupported_status_struct_layout")
    by_field,by_addr=obs
    pairs=[];receipts=[];seen=set()
    for e,width,offset,target in ((mprv,1,0,17),(mpp,2,1,11),(mpie,1,3,7),(upie,1,4,4),(mie,1,5,3),(uie,1,6,0)):
        runtime(e,obj(e.get("value")));b=obj(e.get("value"))
        require(kind(e)=="MemberAccess" and kind(b)=="NamedValue" and b.get("symbol")==base.get("symbol")
                and b.get("type")==typ and resolve(b)==sig,"status_member_base_disagreement")
        addr,name=token(e)
        require(name not in seen and by_field.get((typ,name))=={addr} and by_addr.get(addr)=={(typ,name)}
                and name in layout_fields,"unproven_status_member_token")
        t,bits,o=layout_fields[name]
        require(t==e.get("type") and o==offset and bits==list(range(width)),"status_member_coordinate_disagreement")
        if width==2:binary_enum(t,types,2)
        else:require(t=="logic","unsupported_status_scalar_member")
        seen.add(name);receipts.append({"field":name,"source_offset":o,"width":width,"target_offset":target})
        pairs.extend(pair(sig,o+i,dst,target+i) for i in range(width))
    constant_bits=sorted(set(range(32))-{p["target_bit"] for p in pairs})
    return {"configuration":p1,"selected_branch":"fpu_disabled","pairs":pairs,
            "local_values":zero_records(dst,constant_bits),"member_receipts":receipts,
            "struct":{"signal":sig,"type":typ.split(" ",1)[1],"width":7,
                      "binding":"serialized_layout_and_consistent_observed_member_tokens"},
            "inactive_fs":{"endpoint":f,"dirty_guard":g,"off_constant":off},
            "control_coordinates":[],"truth_rows":0}


def counter(n,dst,owner,types,resolver,raw,declared,inv,pkg):
    resolve=lambda e:resolver(owner,e)
    r=n["right"];c=condition_expr(r)
    require(kind(c)=="BinaryOp" and c.get("type")=="logic" and c.get("op")=="Equality",
            "unsupported_counter_width_guard")
    lit=obj(c.get("right"));leaf=obj(lit.get("operand"))
    require(kind(lit)=="Conversion" and lit.get("type")==PARAM_TYPE and kind(leaf)=="IntegerLiteral"
            and leaf.get("type")=="int" and evaluate(lit,{})==64,"counter_width_literal_disagreement")
    proof=package_width(obj(c.get("left")),owner,resolver,inv,pkg);tag(c,1)
    zeros(obj(r.get("right")),32,"logic","UnbasedUnsizedIntegerLiteral")
    hi=obj(r.get("left"));read=obj(hi.get("value"));bank=obj(read.get("value"));sel=obj(read.get("selector"))
    runtime(r,hi,read,bank,sel)
    require(kind(hi)=="RangeSelect" and hi.get("selectionKind")=="Simple" and hi.get("type")=="logic[63:32]"
            and fixed_literal(obj(hi.get("left")),63)==63 and fixed_literal(obj(hi.get("right")),63)==32,
            "unsupported_counter_high_range")
    require(kind(read)=="ElementSelect" and read.get("type")=="logic[63:0]" and kind(bank)=="NamedValue"
            and bank.get("type")==BANK,"unsupported_counter_bank")
    bs=resolve(bank)
    require(bs is not None and raw.get(bs)==BANK and declared.get(bs)==layout(BANK),"counter_bank_identity_disagreement")
    require(kind(sel)=="RangeSelect" and sel.get("selectionKind")=="Simple" and sel.get("type")=="logic[4:0]"
            and fixed_literal(obj(sel.get("left")),4)==4 and fixed_literal(obj(sel.get("right")),4)==0,
            "unsupported_counter_selector")
    address=enum_endpoint(obj(sel.get("value")),types,12,resolve,raw)
    require(len({dst,bs,address["signal"]})==3,"overlapping_counter_endpoints")
    return {"configuration":proof,"selected_branch":"high_word","bank":{"signal":bs,"type":BANK},
            "address":address,"choices":[{"selector_value":i,"source_packed_indices":[i],
                "pairs":[pair(bs,32+j,dst,j,[i]) for j in range(32)]} for i in range(32)],
            "pairs":[],"local_values":[],"inactive_zero_width":32,
            "control_coordinates":[{"signal":address["signal"],"bit":i} for i in range(5)],
            "truth_rows":32}


def privilege(n,dst,owner,types,resolver,raw,declared,inv):
    resolve=lambda e:resolver(owner,e)
    r=n["right"];c=condition_expr(r)
    require(kind(c)=="UnaryOp" and c.get("op")=="LogicalNot" and c.get("type")=="logic",
            "unsupported_privilege_guard")
    proof=port_value(obj(c.get("operand")),owner,resolver,inv,0);tag(c,1)
    typed_literal(obj(r.get("left")),32,0);corroborate(r,0,32)
    prefix,alt=concat(obj(r.get("right")),WORD,2);zeros(prefix,30,"bit","IntegerLiteral")
    ep=enum_endpoint(alt,types,2,resolve,raw)
    require(ep["signal"]!=dst,"overlapping_privilege_endpoint")
    return {"configuration":proof,"selected_branch":"zero","pairs":[],"local_values":zero_records(dst,range(32)),
            "inactive_enum_endpoint":ep,"control_coordinates":[],"truth_rows":0}


def enum_cast(n,target,types,resolve,raw,declared):
    r=n["right"];mux=obj(r.get("operand"))
    require(kind(r)=="Conversion" and r.get("type")==n["left"].get("type")==n.get("type")
            and kind(mux)=="ConditionalOp" and mux.get("type")==ENC,"unsupported_enum_cast_mux")
    runtime(r,mux)
    guard=whole(condition_expr(mux),"logic",resolve,raw,declared)
    src=selected(obj(mux.get("left")),11,0,resolve,raw,declared)
    zeros(obj(mux.get("right")),12,"logic","UnbasedUnsizedIntegerLiteral")
    dst=target["signal"]
    require(len({dst,guard["signal"],src["signal"]})==3,"overlapping_enum_cast_endpoints")
    return {"pairs":[],"local_values":[],"source":src,
            "branches":[{"guard_level":0,"pairs":[],"local_values":zero_records(dst,range(12))},
                        {"guard_level":1,"pairs":[pair(src["signal"],i,dst,i) for i in range(12)],"local_values":[]}],
            "control_coordinates":[{"signal":guard["signal"],"bit":0}],
            "truth_rows":2,"enum_encoding_membership":"not_required_for_static_cast",
            "binary_domain_size":4096,"declared_member_count":len(target["declared_encodings"])}


def expand(n,context,owner,types,resolver,raw,declared,inv,pkg,obs):
    f=family(n);resolve=lambda e:resolver(owner,e)
    require(f is not None and kind(n)=="Assignment" and n.get("isNonBlocking") is False
            and n.get("op") is None and n.get("timingControl") is None,"unsupported_csr_assignment")
    if f==FAMILIES[3]:
        require(context=="continuous","unsupported_enum_cast_context")
        target=enum_endpoint(n["left"],types,12,resolve,raw)
        c=enum_cast(n,target,types,resolve,raw,declared)
    else:
        require(context=="AlwaysComb" and n.get("type")==n["right"].get("type")==WORD,"unsupported_csr_read_context")
        target=whole(n["left"],WORD,resolve,raw,declared);dst=target["signal"]
        require(target["bits_lsb_first"]==list(range(32)),"csr_target_coordinate_disagreement")
        if f==FAMILIES[0]:c=status(n,dst,owner,types,resolver,raw,declared,inv,obs)
        elif f==FAMILIES[1]:c=counter(n,dst,owner,types,resolver,raw,declared,inv,pkg)
        else:c=privilege(n,dst,owner,types,resolver,raw,declared,inv)
    groups=[c,*c.get("branches",[]),*c.get("choices",[])]
    return {**c,"family":f,"target":target,
            "potential_pairs":sum(len(x.get("pairs",[])) for x in groups),
            "local_value_records":sum(len(x.get("local_values",[])) for x in groups),
            "model_domain":"defined_binary_inputs_only","observation":"rhs_at_assignment_evaluation_not_final_target",
            "functional_influence":"not_proven","guard_feasibility":"not_proven",
            "priority":"not_proven","timing":"not_proven","writer_completeness":"not_proven",
            "permanent_constant":"not_inferred","csr_access_legality":"not_proven"}


def audit_csr_local(ast,index,graph,*,_prepared=None):
    p=_Preparation(ast,index,graph) if _prepared is None else _prepared
    census,residual,replay,cap,resolver,raw,declared,inv,flat,edges=p.common(ast,index,graph)
    types=Types(ast)
    if types.truncated:raise ValueError("package_inventory_budget")
    pkg=package_bounds(ast);obs=observed_members(ast,types)
    rows=[];cost=0
    for occ in census["items"]:
        n=at_pointer(ast,occ["ast_path"]);f=family(n)
        if f is None:continue
        if len(rows)>=MAX_ROWS:raise ValueError("csr_local_row_budget")
        row={k:occ[k] for k in ("ast_path","instance","context","source","historical_status","flat_assignment_id")}
        i=row["flat_assignment_id"];row.update(family=f,coverage="partial",historical_residual=i in residual)
        try:
            require(i is not None and i in cap,"missing_exact_capture")
            original,owner,partial=cap[i]
            require(original is n and owner==row["instance"],"capture_identity_disagreement")
            require(not partial and i in residual,"outside_exact_residual_scope")
            c=expand(n,row["context"],owner,types,resolver.resolve_exact,raw,declared,inv,pkg,obs)
            h=flat["items"][i];access=replay["items"][i]
            require(h["target"]==access["target"]==c["target"]["signal"] and access["target_selection"]=={"kind":"whole"}
                    and h["coverage"]=="partial" and h["edge_count"]==0 and not edges[i]
                    and h["constant_target_bits"]==[] and h.get("reason")=="partial_bit_access",
                    "historical_position_evidence_disagreement")
            reason="conversion_width_unproven_or_changed" if f==FAMILIES[3] else "unsupported_rhs_ConditionalOp"
            require(access.get("reason")==reason and not access.get("events")
                    and h.get("guards",[])==access.get("guards",[]),"historical_access_disagreement")
            c["historical_guards"]=access.get("guards",[])
            if row["context"]=="AlwaysComb":c["control_path"]=control_path(ast,row["ast_path"],require_inside=False)
            else:require(not c["historical_guards"],"unsupported_continuous_guard")
        except Unsupported as exc:
            if "budget" in str(exc):raise
            row["reason"]=str(exc)
        else:
            cost+=c["potential_pairs"]+c["local_value_records"]+c["truth_rows"]+len(c["control_coordinates"])
            if cost>MAX_RECORDS:raise ValueError("csr_local_coordinate_budget")
            row.update(coverage="csr_local_candidates",candidate=c)
        rows.append(row)
    good=[r for r in rows if "candidate" in r]
    counts={"roots":len(rows),"supported":len(good),"partial":len(rows)-len(good),
            "supported_residual":sum(r["historical_residual"] for r in good),"truncated":False}
    for key in ("potential_pairs","local_value_records","truth_rows"):
        counts[key]=sum(r["candidate"][key] for r in good)
    counts["control_coordinates"]=sum(len(r["candidate"]["control_coordinates"]) for r in good)
    return {"schema_version":1,"scope":"bounded_csr_local_multifamily","counts":counts,
            "items":rows,"partial_reasons":dict(Counter(r["reason"] for r in rows if "reason" in r)),
            "historical_replay_exact":True,"historical_graph_promoted":False,"new_historical_edges":0,
            "functional_influence":"not_proven","design_coverage":"not_measured"}
