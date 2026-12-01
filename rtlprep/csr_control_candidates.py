"""PR143: three narrow CSR local logic / composition contracts.

Only exact observed shapes, active elaborated scopes and binary local semantics.
No historical promotion, counter state, CSR legality or trigger behavior proof.
"""
from collections import Counter
from itertools import product
from .array_dependencies import Unsupported,layout
from .constant_indices import evaluate,integer_value,scope_constants
from .dynamic_conversion_candidates import at_pointer,require
from .selection_composition_candidates import obj,kind,runtime,whole,fixed_literal
from .csr_local_candidates import enum_endpoint,binary_enum,port_value,pair
from .parameter_mux_candidates import PARAM_TYPE
from .scalar_control_candidates import signed_literal,tag
from .enum_conversion_candidates import enum_table,literal,corroborate
from .typed_layout import Types,identity
from .enum_member_writes import SYMBOL
from .signed_word_mux_candidates import concat
from .state_conversion_candidates import literal_bits,corroborate as corroborate_bits
from .walker_exclusion_audit import ancestors
from .shared_capture_preparation import _Preparation

WORD="logic[31:0]"
EVENTS="logic[15:0]"
BANK="logic[31:0][31:0]"
FAMILIES=("generated_event_reduce","enum_write_decode","trigger_word_concat")
MAX_ROWS=2000
MAX_RECORDS=32768
MAX_COMPARE=29


def or_leaves(expr):
    # Bounded flattening of the observed 29-way logical OR only.
    todo=[expr];out=[];visits=0
    while todo:
        n=obj(todo.pop());visits+=1
        require(visits<=2*MAX_COMPARE-1,"decode_comparison_budget")
        if kind(n)=="BinaryOp" and n.get("op")=="LogicalOr":
            runtime(n);require(n.get("type")=="logic","decode_or_type")
            todo.extend([n.get("right"),n.get("left")])
        else:out.append(n)
    return out


def family(node):
    l,r=obj(node.get("left")),obj(node.get("right"))
    if kind(l)=="ElementSelect" and l.get("type")=="logic" and kind(l.get("selector"))=="NamedValue" and r.get("op")=="LogicalAnd" and obj(r.get("right")).get("op")=="BitwiseOr":
        return FAMILIES[0]
    if kind(l)=="NamedValue" and l.get("type")=="logic" and r.get("op")=="BinaryAnd" and obj(r.get("right")).get("op")=="LogicalOr":
        # Root recognition independent of identifiers, codes and folded tags.
        todo=[r["right"]];count=0;steps=0
        while todo:
            x=obj(todo.pop());steps+=1
            if steps>2*MAX_COMPARE-1:return None
            if x.get("op")=="LogicalOr":todo.extend([x.get("left"),x.get("right")])
            else:count+=1
        if count==MAX_COMPARE:return FAMILIES[1]
    parts=r.get("operands")
    if kind(l)=="NamedValue" and l.get("type")==WORD and kind(r)=="Concatenation" and isinstance(parts,list) and len(parts)==17 and kind(parts[0])=="NamedValue" and kind(parts[13])=="BinaryOp":
        return FAMILIES[2]
    return None


def scopes(chain):
    last=[i for i,(_,n) in enumerate(chain) if kind(n)=="Instance"]
    require(bool(last),"missing_instance_scope")
    return [(p,n) for p,n in chain[last[-1]+1:] if kind(n) in ("GenerateBlockArray","GenerateBlock","Scope")]


def direct_child(parent,child):
    return child.startswith(parent+"/members/") and child[len(parent+"/members/"):].isdigit()


def active_branch(node):
    require(kind(node)=="GenerateBlock" and node.get("branchKind")=="IfTrue"
            and node.get("isUninstantiated") is False and bool(node.get("name"))
            and not any(kind(x)=="Parameter" for x in node.get("members",[])),
            "unproven_active_generate_branch")


def int_literal(expr,typ,value):
    require(kind(expr)=="Conversion" and expr.get("type")==typ
            and kind(expr.get("operand"))=="IntegerLiteral" and expr["operand"].get("type")=="int"
            and evaluate(expr,{})==value,"integer_literal_disagreement")


def local_literal(expr,owner,resolver,inv,value):
    require(kind(expr)=="NamedValue" and expr.get("type")==PARAM_TYPE and resolver(owner,expr) is None,
            "unsupported_event_width_reference")
    symbol=expr.get("symbol");m=SYMBOL.fullmatch(symbol) if isinstance(symbol,str) else None
    require(m is not None,"malformed_event_width_reference")
    addr,name=m.groups();actual,p=inv[1].get(addr,(None,{}))
    require(actual==owner and p.get("name")==name and p.get("type")==PARAM_TYPE
            and p.get("isLocal") is True and p.get("isPort") is False and p.get("isBody") is True,
            "unproven_event_width_declaration")
    int_literal(obj(p.get("initializer")),PARAM_TYPE,value)
    require(integer_value(p.get("value"))==value and evaluate(expr,{addr:(name,value)})==value,
            "event_width_disagreement")
    return {addr:(name,value)},{"instance":owner,"parameter":name,"value":value}


def event_scope(chain,owner,resolver,inv):
    ss=scopes(chain)
    require([kind(n) for _,n in ss]==["GenerateBlockArray","GenerateBlock","GenerateBlock","GenerateBlock"],
            "unsupported_event_generate_scope")
    (ap,a),(ip,i),(p1,b1),(p2,b2)=ss
    require(all(direct_child(x,y) for x,y in ((ap,ip),(ip,p1),(p1,p2)))
            and i.get("name")=="" and i.get("branchKind")=="LoopIteration"
            and i.get("isUninstantiated") is False,"unproven_generate_iteration")
    active_branch(b1);active_branch(b2)
    token=a.get("loopVariable");m=SYMBOL.fullmatch(token) if isinstance(token,str) else None
    require(m is not None,"unproven_loop_variable")
    ps=[(j,p) for j,p in enumerate(i.get("members",[])) if kind(p)=="Parameter"]
    require(len(ps)==1,"ambiguous_iteration_parameter")
    j,p=ps[0];addr=identity(p)
    require(addr is not None and addr!=m.group(1) and p.get("name")==m.group(2)
            and p.get("type")=="integer" and p.get("isLocal") is True and p.get("isPort") is False
            and p.get("isBody") is True,"unproven_iteration_parameter")
    constants=scope_constants([p])
    require(constants=={addr:(p["name"],3)},"configuration_outside_event_scope")
    c1=obj(b1.get("conditionExpression"));c2=obj(b2.get("conditionExpression"))
    require(kind(c1)=="UnaryOp" and c1.get("op")=="LogicalNot" and c1.get("type")=="logic",
            "unsupported_first_generate_guard")
    _,perf=local_literal(obj(c1.get("operand")),owner,resolver,inv,0);tag(c1,1)
    require(kind(c2)=="BinaryOp" and c2.get("op")=="LogicalAnd" and c2.get("type")=="logic",
            "unsupported_second_generate_guard")
    lo,hi=obj(c2.get("left")),obj(c2.get("right"))
    for n,op in ((lo,"GreaterThan"),(hi,"LessThan")):
        ref=obj(n.get("left"))
        require(kind(n)=="BinaryOp" and n.get("type")=="logic" and n.get("op")==op
                and kind(ref)=="NamedValue" and ref.get("type")=="integer"
                and ref.get("symbol")==addr+" "+p["name"] and evaluate(ref,constants)==3,
                "generate_guard_selector_disagreement")
        tag(n,1)
    int_literal(obj(lo.get("right")),"integer",2)
    add=obj(hi.get("right"))
    require(kind(add)=="BinaryOp" and add.get("type")=="integer" and add.get("op")=="Add",
            "unsupported_generate_upper_bound")
    num=port_value(obj(add.get("left")),owner,resolver,inv,1)
    int_literal(obj(add.get("right")),"integer",3);tag(add,4);tag(c2,1)
    return constants,{"array_ast_path":ap,"iteration_ast_path":ip,
                      "branch_ast_paths":[p1,p2],"parameter_ast_path":ip+"/members/"+str(j),
                      "parameter":p["name"],"value":3,"configuration":[perf,num]}


def selected(expr,typ,base_type,resolve,raw,declared,constants):
    runtime(expr)
    require(kind(expr)=="ElementSelect" and expr.get("type")==typ,"unsupported_generated_select")
    base=obj(expr.get("value"));sel=obj(expr.get("selector"))
    runtime(base)
    require(kind(base)=="NamedValue" and base.get("type")==base_type
            and kind(sel)=="NamedValue" and sel.get("type")=="integer" and resolve(sel) is None
            and evaluate(sel,constants)==3,"generated_selector_disagreement")
    sig=resolve(base)
    require(sig is not None and raw.get(sig)==base_type and declared.get(sig)==layout(base_type),
            "generated_base_identity_disagreement")
    return sig


def logic_node(expr,k,op,typ="logic"):
    runtime(expr)
    require(kind(expr)==k and expr.get("op")==op and expr.get("type")==typ,"logic_shape_disagreement")


def reduce_event(n,owner,types,resolver,raw,declared,inv,chain):
    resolve=lambda e:resolver(owner,e)
    constants,scope=event_scope(chain,owner,resolver,inv)
    dst=selected(n["left"],"logic",WORD,resolve,raw,declared,constants)
    r=n["right"];logic_node(r,"BinaryOp","LogicalAnd")
    l=obj(r.get("left"));logic_node(l,"BinaryOp","LogicalAnd")
    a=obj(l.get("left"));logic_node(a,"BinaryOp","LogicalAnd")
    inhib=[]
    for node in (obj(a.get("left")),obj(a.get("right")),obj(l.get("right"))):
        logic_node(node,"UnaryOp","LogicalNot")
        s=selected(obj(node.get("operand")),"logic",WORD,resolve,raw,declared,constants)
        inhib.append({"signal":s,"bit":3,"role":"inhibit"})
    red=obj(r.get("right"));logic_node(red,"UnaryOp","BitwiseOr")
    mask=obj(red.get("operand"));logic_node(mask,"BinaryOp","BinaryAnd",EVENTS)
    events=whole(obj(mask.get("left")),EVENTS,resolve,raw,declared)
    sl=obj(mask.get("right"));runtime(sl)
    require(kind(sl)=="RangeSelect" and sl.get("selectionKind")=="Simple" and sl.get("type")==EVENTS
            and fixed_literal(obj(sl.get("right")),15)==0,"unsupported_event_range")
    hi=obj(sl.get("left"))
    require(kind(hi)=="BinaryOp" and hi.get("type")==PARAM_TYPE and hi.get("op")=="Subtract",
            "unsupported_event_width_expression")
    wc,width=local_literal(obj(hi.get("left")),owner,resolver,inv,16)
    int_literal(obj(hi.get("right")),PARAM_TYPE,1)
    require(evaluate(hi,wc)==15,"event_range_upper_disagreement")
    bank=selected(obj(sl.get("value")),WORD,BANK,resolve,raw,declared,constants)
    require(len({dst,bank,events["signal"],*(x["signal"] for x in inhib)})==6,
            "overlapping_event_endpoints")
    terms=[{"event":{"signal":events["signal"],"bit":i},
            "mask":{"signal":bank,"bit":i,"packed_indices":[3]}} for i in range(16)]
    coords=inhib+[{"signal":events["signal"],"bit":i,"role":"event"} for i in range(16)]+[
            {"signal":bank,"bit":i,"packed_indices":[3],"role":"mask"} for i in range(16)]
    return {"target":{"signal":dst,"bit":3},"scope":scope,"width":width,
            "logic":{"inhibits":inhib,"terms":terms,"term_operator":"BinaryAnd","reduction":"BitwiseOr",
                     "inhibit_operator":"LogicalNot","combine":"LogicalAnd"},
            "logic_coordinates":coords,"pairs":[],"local_values":[],
            "tables":{"inhibit":[{"levels":list(x),"value":int(not any(x))} for x in product((0,1),repeat=3)],
                      "term":[{"levels":list(x),"value":x[0]&x[1]} for x in product((0,1),repeat=2)],
                      "combine":[{"levels":list(x),"value":x[0]&x[1]} for x in product((0,1),repeat=2)]},
            "truth_rows":16}


def decode(n,owner,types,resolver,raw,declared,inv,chain):
    require(not scopes(chain),"unsupported_decode_scope")
    resolve=lambda e:resolver(owner,e)
    target=whole(n["left"],"logic",resolve,raw,declared)
    r=n["right"];logic_node(r,"BinaryOp","BinaryAnd")
    gate=whole(obj(r.get("left")),"logic",resolve,raw,declared)
    leaves=or_leaves(obj(r.get("right")))
    require(len(leaves)==MAX_COMPARE,"unsupported_decode_count")
    addr=None;symbol=None;codes=[]
    for leaf in leaves:
        logic_node(leaf,"BinaryOp","Equality")
        a,b=obj(leaf.get("left")),obj(leaf.get("right"))
        if addr is None:
            addr=enum_endpoint(a,types,12,resolve,raw);symbol=a.get("symbol");atype=a.get("type")
            et,table=binary_enum(atype,types,12)
        runtime(a)
        require(kind(a)=="NamedValue" and a.get("symbol")==symbol and a.get("type")==atype
                and resolve(a)==addr["signal"],"mixed_decode_address")
        require(kind(b)=="NamedValue" and b.get("type")==et and resolve(b) is None
                and b.get("symbol") in table,"unproven_decode_enum_reference")
        name,code,_=table[b["symbol"]];corroborate(b,code,12)
        codes.append({"name":name,"value":code})
    values=[x["value"] for x in codes]
    require(len(set(values))==MAX_COMPARE and values==list(range(values[0],values[0]+MAX_COMPARE)),
            "unsupported_decode_encoding_sequence")
    require(len({target["signal"],gate["signal"],addr["signal"]})==3,"overlapping_decode_endpoints")
    matched=set(values)
    return {"target":target,"address":addr,"enable":gate,"comparisons":codes,
            "logic":{"compare":"Equality","combine":"LogicalOr","enable_operator":"BinaryAnd"},
            "logic_coordinates":[{"signal":addr["signal"],"bit":i,"role":"address"} for i in range(12)]+[
                {"signal":gate["signal"],"bit":0,"role":"enable"}],
            "truth_table":[{"address":a,"enable":e,"value":int(e and a in matched)}
                           for a in range(4096) for e in (0,1)],
            "truth_rows":8192,"pairs":[],"local_values":[]}


def trigger_parent_localparam(expr,owner,resolver,inv,expected):
    """Exact child parameter port -> immediate parent direct literal localparam.

    Separate from historical port-only chains: no fallback on names or tags,
    no recursive localparam traversal, no generate/package lookup.
    """
    parents,parameters=inv
    parent=parents.get(owner)
    require(parent is not None and parent in parents and parent!=owner,
            "missing_trigger_parameter_parent")
    require(kind(expr)=="NamedValue" and expr.get("type")==PARAM_TYPE
            and resolver(owner,expr) is None,"unsupported_trigger_port_reference")
    symbol=expr.get("symbol");m=SYMBOL.fullmatch(symbol) if isinstance(symbol,str) else None
    require(m is not None,"malformed_trigger_port_symbol")
    addr,name=m.groups();actual,p=parameters.get(addr,(None,{}))
    require(actual==owner and kind(p)=="Parameter" and identity(p)==addr
            and p.get("name")==name and p.get("type")==PARAM_TYPE
            and p.get("isPort") is True and p.get("isLocal") is False
            and p.get("isBody") is False,"unproven_trigger_parameter_port")
    ref=obj(p.get("initializer"))
    require(kind(ref)=="NamedValue" and ref.get("type")==PARAM_TYPE
            and resolver(parent,ref) is None,"unsupported_trigger_parent_reference")
    raw=ref.get("symbol");m=SYMBOL.fullmatch(raw) if isinstance(raw,str) else None
    require(m is not None,"malformed_trigger_parent_symbol")
    pa,pn=m.groups();actual,decl=parameters.get(pa,(None,{}))
    require(pa!=addr and pn==name and actual==parent and kind(decl)=="Parameter"
            and identity(decl)==pa and decl.get("name")==pn and decl.get("type")==PARAM_TYPE
            and decl.get("isLocal") is True and decl.get("isPort") is False
            and decl.get("isBody") is True,"unproven_trigger_parent_localparam")
    int_literal(obj(decl.get("initializer")),PARAM_TYPE,expected)
    require(integer_value(decl.get("value"))==integer_value(p.get("value"))==expected
            and evaluate(ref,{pa:(pn,expected)})==evaluate(expr,{addr:(name,expected)})==expected,
            "trigger_parameter_value_or_tag_disagreement")
    return {"value":expected,"chain":[
        {"instance":owner,"parameter":name,"method":"immediate_parent_reference"},
        {"instance":parent,"parameter":pn,"method":"direct_typed_literal_localparam"}]}


def trigger(n,owner,types,resolver,raw,declared,inv,chain):
    ss=scopes(chain);require(len(ss)==1,"unsupported_trigger_scope")
    path,branch=ss[0];active_branch(branch)
    cond=obj(branch.get("conditionExpression"))
    cfg=trigger_parent_localparam(cond,owner,resolver,inv,1)
    resolve=lambda e:resolver(owner,e)
    dst=whole(n["left"],WORD,resolve,raw,declared)
    parts=concat(n["right"],WORD,17)
    enum=parts[0];typ=enum.get("type")
    entry=types.types.get(typ)
    require(kind(enum)=="NamedValue" and kind(entry)=="EnumType" and resolve(enum) is None,
            "unproven_trigger_enum")
    canonical,width,table=enum_table(entry)
    require(canonical=="logic[3:0]" and width==4 and enum.get("symbol") in table,
            "unsupported_trigger_enum_layout")
    name,code,_=table[enum["symbol"]];corroborate(enum,code,4)
    require(code==2,"unsupported_trigger_enum_code")
    expected={1:(1,1),2:(6,0),3:(1,0),4:(1,0),5:(1,0),6:(2,0),7:(4,1),
              8:(1,0),9:(4,0),10:(1,1),11:(1,0),12:(1,0),15:(1,0),16:(1,0)}
    values={0:(4,code)}
    for j,(w,v) in expected.items():
        e=parts[j]
        require(kind(e)=="IntegerLiteral" and e.get("type")==f"bit[{w-1}:0]","trigger_literal_type")
        bits=literal_bits(e.get("value"),w,"bit");corroborate_bits(e,w,"bit",bits)
        require(sum(int(b)<<i for i,b in enumerate(bits))==v,"trigger_literal_value")
        values[j]=(w,v)
    test=parts[13]
    require(kind(test)=="BinaryOp" and test.get("op")=="Equality" and test.get("type")=="logic"
            and signed_literal(obj(test.get("right")))==1,"unsupported_trigger_parameter_test")
    sec=trigger_parent_localparam(obj(test.get("left")),owner,resolver,inv,0);tag(test,0);values[13]=(1,0)
    src=whole(parts[14],"logic",resolve,raw,declared)
    require(src["signal"]!=dst["signal"],"overlapping_trigger_endpoints")
    # Require the runtime scalar declaration inside this exact active branch.
    ref=parts[14]["symbol"];addr,sname=ref.split(" ",1)
    ds=[m for m in branch.get("members",[]) if kind(m) in ("Variable","Net")
        and identity(m)==addr and m.get("name")==sname and m.get("type")=="logic"]
    require(len(ds)==1,"unproven_trigger_branch_declaration")
    offset=0;local=[];pairs=[]
    for j in reversed(range(17)):
        if j==14:
            pairs.append(pair(src["signal"],0,dst["signal"],offset));offset+=1
        else:
            w,v=values[j]
            local.extend({"target":dst["signal"],"target_bit":offset+i,"value":(v>>i)&1} for i in range(w))
            offset+=w
    require(offset==32 and pairs[0]["target_bit"]==2,"trigger_coordinate_disagreement")
    return {"target":dst,"scope":{"branch_ast_path":path,"configuration":cfg},
            "parameter":sec,"enum":{"type":typ.split(" ",1)[1],"name":name,"value":code},
            "pairs":pairs,"local_values":local,"logic_coordinates":[],
            "truth_table":[{"source_value":v,"assigned_value":sum(x["value"]<<x["target_bit"] for x in local)|(v<<2)} for v in (0,1)],
            "truth_rows":2}


def expand(n,context,owner,types,resolver,raw,declared,inv,chain):
    f=family(n)
    require(f is not None and kind(n)=="Assignment" and context=="continuous"
            and n.get("isNonBlocking") is False and n.get("op") is None
            and n.get("timingControl") is None,"unsupported_csr_control_assignment")
    l,r=n["left"],n["right"]
    require(n.get("type")==l.get("type")==r.get("type"),"csr_control_result_type")
    fn={FAMILIES[0]:reduce_event,FAMILIES[1]:decode,FAMILIES[2]:trigger}[f]
    c=fn(n,owner,types,resolver,raw,declared,inv,chain)
    return {**c,"family":f,"potential_pairs":len(c["pairs"]),"local_value_records":len(c["local_values"]),
            "model_domain":"defined_binary_inputs_only","functional_influence":"not_proven",
            "guard_feasibility":"not_proven","timing":"not_proven","priority":"not_proven",
            "writer_completeness":"not_proven","csr_access_legality":"not_proven",
            "permanent_constant":"not_inferred"}


def audit_csr_control(ast,index,graph,*,_prepared=None):
    p=_Preparation(ast,index,graph) if _prepared is None else _prepared
    census,residual,replay,cap,resolver,raw,declared,inv,flat,edges=p.common(ast,index,graph)
    types=Types(ast)
    if types.truncated:raise ValueError("package_inventory_budget")
    rows=[];cost=0
    for occ in census["items"]:
        n=at_pointer(ast,occ["ast_path"]);f=family(n)
        if f is None:continue
        if len(rows)>=MAX_ROWS:raise ValueError("csr_control_row_budget")
        row={k:occ[k] for k in ("ast_path","instance","context","source","historical_status","flat_assignment_id")}
        i=row["flat_assignment_id"];row.update(family=f,coverage="partial",historical_residual=i in residual)
        try:
            require(i is not None and i in cap,"missing_exact_capture")
            original,owner,partial=cap[i]
            require(original is n and owner==row["instance"],"capture_identity_disagreement")
            require(not partial and i in residual,"outside_exact_residual_scope")
            c=expand(n,row["context"],owner,types,resolver.resolve_exact,raw,declared,inv,ancestors(ast,row["ast_path"]))
            h=flat["items"][i];access=replay["items"][i]
            selection={"kind":"bit","index":3} if f==FAMILIES[0] else {"kind":"whole"}
            reason="source_width_unknown" if f==FAMILIES[2] else "unsupported_rhs_BinaryOp"
            require(h["target"]==access["target"]==c["target"]["signal"] and access["target_selection"]==selection
                    and h["coverage"]=="partial" and h["edge_count"]==0 and not edges[i]
                    and h["constant_target_bits"]==[] and h.get("reason")=="partial_bit_access"
                    and access.get("reason")==reason and not access.get("events") and not access.get("guards")
                    and not h.get("events") and not h.get("guards"),"historical_control_disagreement")
        except Unsupported as exc:
            if "budget" in str(exc):raise
            row["reason"]=str(exc)
        else:
            cost+=c["potential_pairs"]+c["local_value_records"]+c["truth_rows"]+len(c["logic_coordinates"])
            if cost>MAX_RECORDS:raise ValueError("csr_control_coordinate_budget")
            row.update(coverage="csr_control_candidates",candidate=c)
        rows.append(row)
    good=[r for r in rows if "candidate" in r]
    counts={"roots":len(rows),"supported":len(good),"partial":len(rows)-len(good),
            "supported_residual":sum(r["historical_residual"] for r in good),"truncated":False}
    for key in ("potential_pairs","local_value_records","truth_rows"):
        counts[key]=sum(r["candidate"][key] for r in good)
    counts["logic_coordinates"]=sum(len(r["candidate"]["logic_coordinates"]) for r in good)
    return {"schema_version":1,"scope":"bounded_csr_control_multifamily","counts":counts,
            "items":rows,"partial_reasons":dict(Counter(r["reason"] for r in rows if "reason" in r)),
            "historical_replay_exact":True,"historical_graph_promoted":False,"new_historical_edges":0,
            "functional_influence":"not_proven","design_coverage":"not_measured"}
