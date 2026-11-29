"""Exact identity, finite selector domain, packed coordinates and enum refusals."""
import copy
import pytest
from rtlprep.array_dependencies import layout, Unsupported
from rtlprep.selection_composition_candidates import expand, fixed_literal
from rtlprep.typed_layout import Types

ENUM = "11 p::e_t"

def named(name, address, typ="logic"):
    return {"kind":"NamedValue", "type":typ, "symbol":f"{address} {name}"}

def literal(value):
    return {"kind":"IntegerLiteral","type":"int","value":str(value)}

def select(base, index, typ="logic"):
    return {"kind":"ElementSelect","type":typ,"value":base,"selector":index}

def assignment(lhs, rhs):
    return {"kind":"Assignment","type":lhs["type"],"left":lhs,"right":rhs,"isNonBlocking":False}

def setup(family):
    enum_members=[]
    for i in range(4):
        value=f"2'b{i:b}"
        enum_members.append({"kind":"EnumValue","name":f"E{i}","addr":20+i,"value":value,
             "initializer":{"kind":"Conversion","type":"logic[1:0]","operand":
                            {"kind":"IntegerLiteral","type":"bit[1:0]","value":value}}})
    ast={"design":{"members":[{"kind":"Package","name":"p","members":[
         {"kind":"EnumType","name":"e_t","addr":10,"baseType":"logic[1:0]","members":enum_members},
         {"kind":"TypeAlias","name":"e_t","addr":11,"target":"10 p::e_t"}]}]}}
    raw={"top.dst":"logic","top.gate":"logic","top.data":"logic[31:0]",
         "top.sel":"logic[4:0]","top.word":"logic[31:0][4:0]","top.enum":ENUM}
    symbols={"1 dst":"top.dst","2 gate":"top.gate","3 data":"top.data",
             "4 sel":"top.sel","5 word":"top.word","6 enum":"top.enum"}
    if family=="dynamic":
        rhs={"kind":"BinaryOp","type":"logic","op":"BinaryAnd","left":named("gate",2),
             "right":select(named("data",3,raw["top.data"]),named("sel",4,raw["top.sel"]))}
    elif family=="packed":
        raw["top.dst"]="logic[4:0]"
        rhs=select(named("word",5,raw["top.word"]),literal(31),raw["top.dst"])
    else:
        rhs=select(named("enum",6,ENUM),literal(0))
    node=assignment(named("dst",1,raw["top.dst"]),rhs)
    return [node,"continuous",Types(ast),lambda e:symbols.get(e.get("symbol")),
            raw,{n:layout(t) for n,t in raw.items() if layout(t) is not None}]

@pytest.mark.parametrize("reverse",[False,True])
def test_dynamic(reverse):
    a=setup("dynamic")
    rhs=a[0]["right"]
    if reverse: rhs["left"],rhs["right"]=rhs["right"],rhs["left"]
    before=copy.deepcopy(a[0])
    x=expand(*a)
    assert a[0]==before
    assert x["potential_pairs"]==38
    assert x["model"]["selection_operand"]==(0 if reverse else 1)
    assert x["model"]["choices"]==[{"selector_value":j,"data_bit":j} for j in range(32)]
    assert {(p["source"],p["source_bit"],p["role"]) for p in x["pairs"]}==(
        {("top.gate",0,"gate")}|{("top.data",i,"conditional_data") for i in range(32)}|
        {("top.sel",i,"selector") for i in range(5)})
    assert all(p["target"]=="top.dst" and p["target_bit"]==0 and not p["source_packed_indices"] for p in x["pairs"])

@pytest.mark.parametrize("lane",[0,1,31])
def test_packed(lane):
    a=setup("packed")
    a[0]["right"]["selector"]=literal(lane)
    x=expand(*a)
    assert x["model"]["outer_index"]==lane
    assert x["potential_pairs"]==5
    assert [(p["source_packed_indices"],p["source_bit"],p["target_bit"]) for p in x["pairs"]]==[([lane],b,b) for b in range(5)]

@pytest.mark.parametrize("bit",[0,1])
def test_enum(bit):
    a=setup("enum")
    a[0]["right"]["selector"]=literal(bit)
    x=expand(*a)
    assert x["model"]["declared_encodings"]==[0,1,2,3]
    assert x["model"]["reachability"]=="not_proven"
    assert x["pairs"]==[{"source":"top.enum","source_packed_indices":[],"source_bit":bit,
                         "target":"top.dst","target_packed_indices":[],"target_bit":0,"role":"positional"}]

@pytest.mark.parametrize("bad",["nba","timing","compound","context","result_type","selector_width",
        "data_width","selector_tag","read_tag","target_tag","gate_alias","missing_signal","raw_type",
        "wrong_layout","two_reads","wrong_operator","selector_expression"])
def test_dynamic_refusals(bad):
    a=setup("dynamic"); node=a[0]; rhs=node["right"]; read=rhs["right"]
    if bad=="nba": node["isNonBlocking"]=True
    elif bad=="timing": node["timingControl"]={}
    elif bad=="compound": node["op"]="BinaryAnd"
    elif bad=="context": a[1]="AlwaysFF"
    elif bad=="result_type": rhs["type"]="logic[1:0]"
    elif bad=="selector_width": read["selector"]["type"]="logic[5:0]"
    elif bad=="data_width": read["value"]["type"]="logic[15:0]"
    elif bad=="selector_tag": read["selector"]["constant"]="5'b0"
    elif bad=="read_tag": read["constant"]="1'b0"
    elif bad=="target_tag": node["left"]["constant"]="1'b0"
    elif bad=="gate_alias": rhs["left"]=copy.deepcopy(node["left"])
    elif bad=="missing_signal": read["value"]["symbol"]="999 data"
    elif bad=="raw_type": a[4]["top.data"]="logic[15:0]"
    elif bad=="wrong_layout": a[5]["top.data"]=layout("logic[15:0]")
    elif bad=="two_reads": rhs["left"]=copy.deepcopy(read)
    elif bad=="wrong_operator": rhs["op"]="BinaryOr"
    elif bad=="selector_expression": read["selector"]={"kind":"BinaryOp","op":"Add","type":"logic[4:0]"}
    with pytest.raises(Unsupported): expand(*a)

@pytest.mark.parametrize("family,bad",[("packed","out_of_range"),("packed","dynamic"),
       ("packed","tag"),("packed","wrong_shape"),("enum","out_of_range"),("enum","tag"),
       ("enum","missing_type"),("enum","raw_mismatch"),("enum","wrong_value"),("enum","duplicate_code")])
def test_fixed_refusals(family,bad):
    a=setup(family); rhs=a[0]["right"]
    if bad=="out_of_range": rhs["selector"]=literal(32 if family=="packed" else 2)
    elif bad=="dynamic": rhs["selector"]=named("sel",4,"logic[4:0]")
    elif bad=="tag": rhs["selector"]["constant"]="42"
    elif bad=="wrong_shape": rhs["value"]["type"]="logic[15:0][4:0]"
    elif bad=="missing_type": a[2].types.clear()
    elif bad=="raw_mismatch": a[4]["top.enum"]="logic[1:0]"
    elif bad=="wrong_value": a[2].types["10 p::e_t"]["members"][0]["value"]="2'b1"
    elif bad=="duplicate_code":
        m=a[2].types["10 p::e_t"]["members"]; m[1]["value"]=m[0]["value"];m[1]["initializer"]=copy.deepcopy(m[0]["initializer"])
    with pytest.raises(Unsupported): expand(*a)

@pytest.mark.parametrize("value",[-1,32,100000])
def test_fixed_literal_bounds(value):
    with pytest.raises(Unsupported): fixed_literal(literal(value),31)


def fake_audit():
    from types import SimpleNamespace
    node,context,_,resolve,raw,declared=setup("dynamic")
    ast={"node":node}
    index={};graph={}
    occ={"ast_path":"/node","instance":"top","context":context,"source":{},
         "historical_status":"captured","flat_assignment_id":0}
    replay={"items":[{"target_selection":{"kind":"whole"}}]}
    cap={0:(node,"top",False)}
    flat={"items":[{"target":"top.dst","coverage":"partial","edge_count":0,"constant_target_bits":[]}]}
    prepared=SimpleNamespace(common=lambda *_:({"items":[occ]},{0},replay,cap,
        SimpleNamespace(resolve_exact=lambda owner,e:resolve(e)),raw,declared,None,flat,{0:[]}))
    return ast,index,graph,prepared,cap

@pytest.mark.parametrize("budget",["MAX_ROWS","MAX_COORDINATES"])
def test_audit_budget(monkeypatch,budget):
    import rtlprep.selection_composition_candidates as module
    ast,index,graph,p,_=fake_audit()
    monkeypatch.setattr(module,budget,0)
    with pytest.raises(ValueError,match="budget"):
        module.audit_selection_composition(ast,index,graph,_prepared=p)


def test_capture_identity_refusal():
    from rtlprep.selection_composition_candidates import audit_selection_composition
    ast,index,graph,p,cap=fake_audit()
    assert audit_selection_composition(ast,index,graph,_prepared=p)["counts"]["supported"]==1
    cap[0]=(copy.deepcopy(ast["node"]),"top",False)
    r=audit_selection_composition(ast,index,graph,_prepared=p)
    assert r["counts"]["supported"]==0
    assert r["partial_reasons"]=={"capture_identity_disagreement":1}
