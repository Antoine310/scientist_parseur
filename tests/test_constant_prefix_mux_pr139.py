"""Positive truth tables, identity/type/refusal boundaries and audit budgets."""
import copy
import pytest
from rtlprep.array_dependencies import Unsupported,layout
from rtlprep.constant_prefix_mux_candidates import expand,audit_constant_prefix_mux
from test_selection_composition_pr129 import named,assignment,setup
from test_enum_word_mux_pr133 import compare

def sample(enum=False):
    _,_,types,_,raw,_=setup("enum")
    raw["top.dst"]="logic[5:0]"
    symbols={"1 dst":"top.dst","2 gate":"top.gate","6 enum":"top.enum"}
    params={}
    for addr,name,value in [(30,"A",7),(31,"B",5)]:
        lit={"kind":"IntegerLiteral","type":"bit[4:0]","value":f"5'b{value:b}"}
        params[str(addr)]=("p",{"kind":"Parameter","addr":addr,"name":name,"type":"logic[4:0]",
            "isLocal":True,"isPort":False,"isBody":True,"value":lit["value"],
            "initializer":{"kind":"Conversion","type":"logic[4:0]","operand":lit}})
    cond=compare(1) if enum else named("gate",2)
    mux={"kind":"ConditionalOp","type":"logic[4:0]","conditions":[{"expr":cond}],
         "left":named("A",30,"logic[4:0]"),"right":named("B",31,"logic[4:0]")}
    rhs={"kind":"Concatenation","type":"logic[5:0]","operands":[
        {"kind":"IntegerLiteral","type":"bit[0:0]","value":"1'b0"},mux]}
    return [assignment(named("dst",1,"logic[5:0]"),rhs),"AlwaysComb",types,
            lambda e:symbols.get(e.get("symbol")),raw,{k:layout(v) for k,v in raw.items() if layout(v)},params,{}]

@pytest.mark.parametrize("enum,expected",[(False,[5,7]),(True,[5,7,5,5])])
def test_local_table(enum,expected):
    a=sample(enum);before=copy.deepcopy(a[0]);c=expand(*a)
    assert a[0]==before and c["potential_pairs"]==0
    assert [r["assigned_value"] for r in c["truth_table"]]==expected
    for r in c["truth_table"]:
        assert len(r["bits_lsb_first"])==6 and sum(b*2**i for i,b in enumerate(r["bits_lsb_first"]))==r["assigned_value"]
    assert c["local_value_records"]==6*len(expected) and c["priority"]=="not_proven"

@pytest.mark.parametrize("bad",["context","nba","timing","compound","target_type","prefix","prefix_tag",
    "mux_tag","pattern","guard_tag","guard_symbol","wrong_parameter_symbol","wrong_parameter_name",
    "wrong_parameter_type","nonlocal","wrong_initializer","unknown","declaration_value","reference_tag",
    "scope_collision","mixed_package","enum_operator","enum_member","enum_tag"])
def test_refusals(bad):
    a=sample(bad.startswith("enum_"));n=a[0];prefix,mux=n["right"]["operands"];g=mux["conditions"][0]["expr"]
    p=a[6]["30"][1];leaf=p["initializer"]["operand"]
    if bad=="context":a[1]="AlwaysFF"
    elif bad=="nba":n["isNonBlocking"]=True
    elif bad=="timing":n["timingControl"]={}
    elif bad=="compound":n["op"]="Add"
    elif bad=="target_type":n["left"]["type"]="logic[6:0]"
    elif bad=="prefix":prefix["value"]="1'b1"
    elif bad=="prefix_tag":prefix["constant"]="1'b1"
    elif bad=="mux_tag":mux["constant"]="5'b0"
    elif bad=="pattern":mux["conditions"][0]["pattern"]={}
    elif bad=="guard_tag":g["constant"]="1'b0"
    elif bad=="guard_symbol":g["symbol"]="99 gate"
    elif bad=="wrong_parameter_symbol":mux["left"]["symbol"]="99 A"
    elif bad=="wrong_parameter_name":mux["left"]["symbol"]="30 B"
    elif bad=="wrong_parameter_type":mux["left"]["type"]="logic[3:0]"
    elif bad=="nonlocal":p["isLocal"]=False
    elif bad=="wrong_initializer":p["initializer"]["kind"]="NamedValue"
    elif bad=="unknown":leaf["value"]="5'bx"
    elif bad=="declaration_value":p["value"]="5'b0"
    elif bad=="reference_tag":mux["left"]["constant"]="5'b0"
    elif bad=="scope_collision":a[7]["30"]=("top",p)
    elif bad=="mixed_package":a[6]["31"]=("other",a[6]["31"][1])
    elif bad=="enum_operator":g["op"]="Inequality"
    elif bad=="enum_member":g["right"]["symbol"]="99 E1"
    elif bad=="enum_tag":g["right"]["constant"]="2'b11"
    with pytest.raises(Unsupported):expand(*a)

@pytest.mark.parametrize("bad",["capture","partial_context","edge","residual","row_budget","value_budget","writer_budget"])
def test_audit_boundary(monkeypatch,bad):
    from types import SimpleNamespace
    import rtlprep.constant_prefix_mux_candidates as m
    n,context,types,resolve,raw,declared,params,local=sample()
    path="/p/body/expr"
    ast={"p":{"kind":"ProceduralBlock","procedureKind":"AlwaysComb",
              "body":{"kind":"ExpressionStatement","expr":n}}}
    occ={"ast_path":path,"instance":"top","context":context,"source":{},
         "historical_status":"captured","flat_assignment_id":0}
    cap={0:(n,"top",False)};residual={0}
    hist={"target":"top.dst","coverage":"partial","edge_count":0,"constant_target_bits":[]}
    access={"target_selection":{"kind":"whole"},"reason":"unsupported_rhs_ConditionalOp","guards":[]}
    p=SimpleNamespace(common=lambda *_:({"items":[occ]},residual,{"items":[access]},cap,
        SimpleNamespace(resolve_exact=lambda owner,e:resolve(e)),raw,declared,({},local),{"items":[hist]},{0:[]}))
    monkeypatch.setattr(m,"Types",lambda _:types)
    monkeypatch.setattr(m,"package_bounds",lambda _:params)
    assert audit_constant_prefix_mux(ast,{}, {},_prepared=p)["counts"]["supported"]==1
    if bad=="capture":cap[0]=(copy.deepcopy(n),"top",False)
    elif bad=="partial_context":cap[0]=(n,"top",True)
    elif bad=="edge":hist["edge_count"]=1
    elif bad=="residual":residual.clear()
    else:
        monkeypatch.setattr(m,{"row_budget":"MAX_ROWS","value_budget":"MAX_VALUES","writer_budget":"MAX_WRITERS"}[bad],0)
        with pytest.raises(ValueError,match="budget"):audit_constant_prefix_mux(ast,{}, {},_prepared=p)
        return
    assert audit_constant_prefix_mux(ast,{}, {},_prepared=p)["counts"]["supported"]==0
