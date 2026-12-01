"""Three separate local contracts; malformed identities and scopes fail closed."""
import copy
from types import SimpleNamespace
import pytest
from rtlprep.array_dependencies import Unsupported,layout
from rtlprep.csr_control_candidates import expand,audit_csr_control,FAMILIES,WORD,EVENTS,BANK,trigger_parent_localparam
from rtlprep.parameter_mux_candidates import PARAM_TYPE
from rtlprep.typed_layout import Types
from test_csr_local_pr142 import enum_decl,signed,param,cat,eq,rng
from test_selection_composition_pr129 import named,literal,assignment,select

CSR="31 p::csr_t";TRIGGER="40 p::trigger_t"

def binary(op,a,b,typ="logic"):
    return {"kind":"BinaryOp","op":op,"type":typ,"left":a,"right":b}

def unary(op,a):
    return {"kind":"UnaryOp","op":op,"type":"logic","operand":a}

def intconv(v):
    return {"kind":"Conversion","type":"integer","operand":literal(v)}

def bitlit(w,v):
    return {"kind":"IntegerLiteral","type":f"bit[{w-1}:0]","value":f"{w}'d{v}"}

def sample(f):
    pkg=enum_decl("csr_t",30,12,[0,*range(0x323,0x340)])+enum_decl("trigger_t",40,4,[2,3,4,5])
    types=Types({"design":{"members":[{"kind":"Package","name":"p","members":pkg}]}})
    params=[param("perf",51,0,True),param("num",52,1),param("debug",53,1),param("secure",54,0),param("events",55,16,True)]
    raw={"top.dst":WORD if f!=FAMILIES[1] else "logic","top.lower":WORD,"top.upper":WORD,
         "top.inhibit":WORD,"top.events":EVENTS,"top.mask":BANK,"top.addr":CSR,"top.enable":"logic",
         "top.trigger.exec":"logic"}
    names=list(raw);symbols={f"{i+1} {x.rsplit('.',1)[1]}":x for i,x in enumerate(names)}
    def nv(name):
        p="top."+name
        return named(p.rsplit(".",1)[1],names.index(p)+1,raw[p])
    def resolve(owner,e):return symbols.get(e.get("symbol")) if owner=="top" else None
    inv=({"top":None},{str(p["addr"]):("top",p) for p in params})
    ip="/design/members/1";base=ip+"/body/members/0"
    chain=[(ip,{"kind":"Instance","name":"top"})]
    if f==FAMILIES[0]:
        def idx():return {**named("i",61,"integer"),"constant":"3"}
        def sel(n,typ="logic"):return select(nv(n),idx(),typ)
        lo=unary("LogicalNot",sel("lower"));hi=unary("LogicalNot",sel("upper"));inh=unary("LogicalNot",sel("inhibit"))
        sl=rng(sel("mask",WORD),15,0)
        sl["left"]=binary("Subtract",named("events",55,PARAM_TYPE),signed(1),PARAM_TYPE)
        mask=binary("BinaryAnd",nv("events"),sl,EVENTS)
        rhs=binary("LogicalAnd",binary("LogicalAnd",binary("LogicalAnd",lo,hi),inh),unary("BitwiseOr",mask))
        node=assignment(sel("dst"),rhs)
        gp={"kind":"Parameter","name":"i","addr":61,"type":"integer","value":"3",
            "isLocal":True,"isPort":False,"isBody":True}
        cond1=unary("LogicalNot",named("perf",51,PARAM_TYPE))
        cond2=binary("LogicalAnd",binary("GreaterThan",idx(),intconv(2)),
                     binary("LessThan",idx(),binary("Add",named("num",52,PARAM_TYPE),intconv(3),"integer")))
        b2={"kind":"GenerateBlock","name":"counter","branchKind":"IfTrue","isUninstantiated":False,
            "conditionExpression":cond2,"members":[]}
        b1={"kind":"GenerateBlock","name":"perf","branchKind":"IfTrue","isUninstantiated":False,
            "conditionExpression":cond1,"members":[b2]}
        it={"kind":"GenerateBlock","name":"","branchKind":"LoopIteration","isUninstantiated":False,"members":[gp,b1]}
        ar={"kind":"GenerateBlockArray","loopVariable":"60 i","members":[it]}
        chain.extend([(base,ar),(base+"/members/0",it),(base+"/members/0/members/1",b1),
                      (base+"/members/0/members/1/members/0",b2)])
    elif f==FAMILIES[1]:
        leaves=[eq(nv("addr"),named(f"E{j}",3000+j,"30 p::csr_t")) for j in range(1,30)]
        expr=leaves[0]
        for x in leaves[1:]:expr=binary("LogicalOr",expr,x)
        node=assignment(nv("dst"),binary("BinaryAnd",nv("enable"),expr))
    else:
        inv[0]["top"]="parent";inv[0]["parent"]=None
        for port,parent_addr,nm,v in ((53,153,"debug",1),(54,154,"secure",0)):
            inv[1][str(port)][1]["initializer"]=named(nm,parent_addr,PARAM_TYPE)
            inv[1][str(parent_addr)]=("parent",param(nm,parent_addr,v,True))
        decl={"kind":"Variable","name":"exec","addr":9,"type":"logic"}
        branch={"kind":"GenerateBlock","name":"trigger","branchKind":"IfTrue","isUninstantiated":False,
                "conditionExpression":named("debug",53,PARAM_TYPE),"members":[decl]}
        chain.append((base,branch))
        rhs=cat(named("E0",4000,TRIGGER),bitlit(1,1),bitlit(6,0),bitlit(1,0),bitlit(1,0),
                bitlit(1,0),bitlit(2,0),bitlit(4,1),bitlit(1,0),bitlit(4,0),bitlit(1,1),
                bitlit(1,0),bitlit(1,0),eq(named("secure",54,PARAM_TYPE),signed(1)),
                nv("trigger.exec"),bitlit(1,0),bitlit(1,0))
        node=assignment(nv("dst"),rhs)
    return [node,"continuous","top",types,resolve,raw,{k:layout(v) for k,v in raw.items() if layout(v) is not None},inv,chain]

@pytest.mark.parametrize("f,expected",tuple(zip(FAMILIES,[(0,0,16,35),(0,0,8192,13),(1,31,2,0)])))
def test_contracts(f,expected):
    a=sample(f);before=copy.deepcopy(a[0]);c=expand(*a)
    assert a[0]==before and c["family"]==f
    assert (c["potential_pairs"],c["local_value_records"],c["truth_rows"],len(c["logic_coordinates"]))==expected
    assert c["permanent_constant"]=="not_inferred" and c["csr_access_legality"]=="not_proven"
    if f==FAMILIES[0]:
        assert c["target"]=={"signal":"top.dst","bit":3}
        assert len(c["logic"]["terms"])==16
        assert [x["value"] for x in c["tables"]["inhibit"]]==[1,0,0,0,0,0,0,0]
    elif f==FAMILIES[1]:
        assert [x["value"] for x in c["comparisons"]]==list(range(0x323,0x340))
        assert sum(x["value"] for x in c["truth_table"])==29
    else:
        assert c["pairs"][0]["target_bit"]==2
        for receipt,nm,v in ((c["scope"]["configuration"],"debug",1),(c["parameter"],"secure",0)):
            assert receipt=={"value":v,"chain":[{"instance":"top","parameter":nm,"method":"immediate_parent_reference"},
                {"instance":"parent","parameter":nm,"method":"direct_typed_literal_localparam"}]}
        assert c["truth_table"]==[{"source_value":0,"assigned_value":0x28001040},
                                  {"source_value":1,"assigned_value":0x28001044}]

@pytest.mark.parametrize("f",FAMILIES)
@pytest.mark.parametrize("bad",["context","nba","compound","timing","result_type","target_tag"])
def test_common_refusals(f,bad):
    a=sample(f);n=a[0]
    if bad=="context":a[1]="AlwaysComb"
    elif bad=="nba":n["isNonBlocking"]=True
    elif bad=="compound":n["op"]="Add"
    elif bad=="timing":n["timingControl"]={}
    elif bad=="result_type":n["type"]="bit"
    elif bad=="target_tag":n["left"]["constant"]="0"
    with pytest.raises(Unsupported):expand(*a)

@pytest.mark.parametrize("bad",["loop_identity","iteration_value","inactive","nested_scope","perf_param",
    "num_param","width_decl","width_symbol","index_symbol","index_tag","inhibit_alias","reduce_op",
    "term_op","range_low","range_width","bank_type"])
def test_event_refusals(bad):
    a=sample(FAMILIES[0]);n=a[0];r=n["right"];sl=r["right"]["operand"]["right"];ch=a[8]
    if bad=="loop_identity":ch[1][1]["loopVariable"]="99 other"
    elif bad=="iteration_value":ch[2][1]["members"][0]["value"]="2"
    elif bad=="inactive":ch[4][1]["isUninstantiated"]=True
    elif bad=="nested_scope":ch.pop()
    elif bad=="perf_param":a[7][1]["51"][1]["value"]="1"
    elif bad=="num_param":a[7][1]["52"][1]["value"]="2"
    elif bad=="width_decl":a[7][1]["55"][1]["value"]="15"
    elif bad=="width_symbol":sl["left"]["left"]["symbol"]="99 events"
    elif bad=="index_symbol":sl["value"]["selector"]["symbol"]="99 i"
    elif bad=="index_tag":sl["value"]["selector"]["constant"]="4"
    elif bad=="inhibit_alias":r["left"]["right"]=copy.deepcopy(r["left"]["left"]["left"])
    elif bad=="reduce_op":r["right"]["op"]="BitwiseAnd"
    elif bad=="term_op":r["right"]["operand"]["op"]="BinaryOr"
    elif bad=="range_low":sl["right"]["value"]="1"
    elif bad=="range_width":sl["left"]["right"]["operand"]["value"]="2"
    elif bad=="bank_type":a[5]["top.mask"]="logic[30:0][31:0]"
    with pytest.raises(Unsupported):expand(*a)

@pytest.mark.parametrize("bad",["enable_tag","compare_op","enum_symbol","enum_value","duplicate","address_symbol",
    "address_type","compare_type","or_tag","missing_compare","noncontiguous"])
def test_decode_refusals(bad):
    a=sample(FAMILIES[1]);r=a[0]["right"];last=r["right"]["right"]
    members=a[3].types["30 p::csr_t"]["members"]
    if bad=="enable_tag":r["left"]["constant"]="1'b1"
    elif bad=="compare_op":last["op"]="Inequality"
    elif bad=="enum_symbol":last["right"]["symbol"]="99 E29"
    elif bad=="enum_value":members[-1]["value"]="12'd0"
    elif bad=="duplicate":last["right"]=copy.deepcopy(r["right"]["left"]["right"]["right"])
    elif bad=="address_symbol":last["left"]["symbol"]="99 addr"
    elif bad=="address_type":last["left"]["type"]="logic[11:0]"
    elif bad=="compare_type":last["type"]="bit"
    elif bad=="or_tag":r["right"]["constant"]="1'b1"
    elif bad=="missing_compare":r["right"]=r["right"]["left"]
    elif bad=="noncontiguous":
        members[-1]["value"]="12'd900";members[-1]["initializer"]["operand"]["value"]="12'd900"
    with pytest.raises(Unsupported):expand(*a)

@pytest.mark.parametrize("bad",["scope","inactive","debug","secure","enum_code","enum_symbol",
    "literal","literal_width","parameter_op","parameter_rhs","runtime_tag","runtime_decl"])
def test_trigger_refusals(bad):
    a=sample(FAMILIES[2]);parts=a[0]["right"]["operands"];branch=a[8][1][1]
    if bad=="scope":a[8].pop()
    elif bad=="inactive":branch["isUninstantiated"]=True
    elif bad=="debug":a[7][1]["53"][1]["value"]="0"
    elif bad=="secure":a[7][1]["54"][1]["value"]="1"
    elif bad=="enum_code":parts[0]["symbol"]="4001 E1"
    elif bad=="enum_symbol":parts[0]["symbol"]="99 E0"
    elif bad=="literal":parts[1]["value"]="1'd0"
    elif bad=="literal_width":parts[2]["type"]="bit[4:0]"
    elif bad=="parameter_op":parts[13]["op"]="Inequality"
    elif bad=="parameter_rhs":parts[13]["right"]["operand"]["value"]="0"
    elif bad=="runtime_tag":parts[14]["constant"]="1'b0"
    elif bad=="runtime_decl":branch["members"][0]["addr"]=99
    with pytest.raises(Unsupported):expand(*a)

@pytest.mark.parametrize("bad",["capture","partial","residual","edge","reason","row_budget","coordinate_budget"])
def test_audit_boundary(monkeypatch,bad):
    import rtlprep.csr_control_candidates as m
    n,context,owner,types,resolver,raw,declared,inv,chain=sample(FAMILIES[1])
    ast={"node":n};cap={0:(n,owner,False)};residual={0}
    occ={"ast_path":"/node","instance":owner,"context":context,"source":{},"historical_status":"captured","flat_assignment_id":0}
    h={"target":"top.dst","coverage":"partial","edge_count":0,"constant_target_bits":[],"reason":"partial_bit_access"}
    access={"target":"top.dst","target_selection":{"kind":"whole"},"reason":"unsupported_rhs_BinaryOp"}
    p=SimpleNamespace(common=lambda *_:({"items":[occ]},residual,{"items":[access]},cap,
        SimpleNamespace(resolve_exact=resolver),raw,declared,inv,{"items":[h]},{0:[]}))
    monkeypatch.setattr(m,"Types",lambda _:types);monkeypatch.setattr(m,"ancestors",lambda *_:chain)
    assert audit_csr_control(ast,{}, {},_prepared=p)["counts"]["supported"]==1
    if bad=="capture":cap[0]=(copy.deepcopy(n),owner,False)
    elif bad=="partial":cap[0]=(n,owner,True)
    elif bad=="residual":residual.clear()
    elif bad=="edge":h["edge_count"]=1
    elif bad=="reason":access["reason"]="other"
    else:
        monkeypatch.setattr(m,{"row_budget":"MAX_ROWS","coordinate_budget":"MAX_RECORDS"}[bad],0)
        with pytest.raises(ValueError,match="budget"):audit_csr_control(ast,{}, {},_prepared=p)
        return
    assert audit_csr_control(ast,{}, {},_prepared=p)["counts"]["supported"]==0

@pytest.mark.parametrize("bad",["missing_parent","child_owner","child_address","child_role","direct_port_literal",
    "wrong_parent_owner","parent_address","parent_role","parent_name","parent_type",
    "parent_value","parent_initializer","reference_tag","child_tag","runtime_parent","ambiguous_parent"])
def test_trigger_parent_localparam_refusals(bad):
    a=sample(FAMILIES[2]);inv=a[7];parents,params=inv
    ref=a[8][1][1]["conditionExpression"];child=params["53"][1];terminal=params["153"][1]
    resolver=a[4]
    assert trigger_parent_localparam(ref,"top",resolver,inv,1)["value"]==1
    if bad=="missing_parent":parents["top"]=None
    elif bad=="child_owner":params["53"]=("parent",child)
    elif bad=="child_address":child["addr"]=99
    elif bad=="child_role":child["isLocal"]=True
    elif bad=="direct_port_literal":child["initializer"]=signed(1)
    elif bad=="wrong_parent_owner":params["153"]=("other",terminal)
    elif bad=="parent_address":terminal["addr"]=99
    elif bad=="parent_role":terminal.update(isLocal=False,isPort=True,isBody=False)
    elif bad=="parent_name":terminal["name"]="other"
    elif bad=="parent_type":terminal["type"]="int"
    elif bad=="parent_value":terminal["value"]="0"
    elif bad=="parent_initializer":terminal["initializer"]=named("debug",999,PARAM_TYPE)
    elif bad=="reference_tag":child["initializer"]["constant"]="0"
    elif bad=="child_tag":ref["constant"]="0"
    elif bad=="runtime_parent":resolver=lambda owner,e:"parent.debug" if owner=="parent" else None
    elif bad=="ambiguous_parent":params.pop("153")
    with pytest.raises(Unsupported):trigger_parent_localparam(ref,"top",resolver,inv,1)
