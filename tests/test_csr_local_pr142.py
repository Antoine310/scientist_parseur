"""Four independent synthetic family contracts and deliberate refusals."""
import copy
from types import SimpleNamespace
import pytest
from rtlprep.array_dependencies import Unsupported,layout
from rtlprep.csr_local_candidates import expand,audit_csr_local,FAMILIES,WORD,BANK,ENC
from rtlprep.parameter_mux_candidates import PARAM_TYPE
from rtlprep.typed_layout import Types
from rtlprep.packed_members import observed_members
from test_selection_composition_pr129 import named,literal,assignment,select

PRIV="11 p::priv_t";FS="21 p::fs_t";CSR="31 p::csr_t";STATUS="41 p::status_t"

def enum_decl(name,addr,width,values):
    typ=f"logic[{width-1}:0]"
    members=[]
    for i,v in enumerate(values):
        raw=f"{width}'d{v}"
        members.append({"kind":"EnumValue","name":f"E{i}","addr":addr*100+i,"value":raw,
            "initializer":{"kind":"Conversion","type":typ,"operand":{"kind":"IntegerLiteral","type":f"bit[{width-1}:0]","value":raw}}})
    return [{"kind":"EnumType","name":name,"addr":addr,"baseType":typ,"members":members},
            {"kind":"TypeAlias","name":name,"addr":addr+1,"target":f"{addr} p::{name}"}]

def signed(v):
    return {"kind":"Conversion","type":PARAM_TYPE,"operand":literal(v)}

def param(name,addr,value,local=False):
    return {"kind":"Parameter","name":name,"addr":addr,"type":PARAM_TYPE,"value":str(value),
            "initializer":signed(value),"isLocal":local,"isPort":not local,"isBody":local}

def zero(w,unbased=False):
    return {"kind":"UnbasedUnsizedIntegerLiteral" if unbased else "IntegerLiteral",
            "type":f"{'logic' if unbased else 'bit'}[{w-1}:0]","value":f"{w}'d0"}

def typed(w,v):
    return {"kind":"Conversion","type":f"logic[{w-1}:0]",
            "operand":{"kind":"IntegerLiteral","type":f"bit[{w-1}:0]","value":f"{w}'d{v}"}}

def cat(*items):
    return {"kind":"Concatenation","type":WORD,"operands":list(items)}

def mux(c,a,b,typ=WORD):
    return {"kind":"ConditionalOp","type":typ,"conditions":[{"expr":c}],"left":a,"right":b}

def eq(a,b):
    return {"kind":"BinaryOp","type":"logic","op":"Equality","left":a,"right":b}

def rng(base,hi,lo):
    return {"kind":"RangeSelect","type":f"logic[{hi}:{lo}]","selectionKind":"Simple","value":base,
            "left":literal(hi),"right":literal(lo)}

def sample(f):
    pkg=enum_decl("priv_t",10,2,range(4))+enum_decl("fs_t",20,2,range(4))+enum_decl("csr_t",30,12,[0,1,2748,4095])
    pkg.append({"kind":"TypeAlias","name":"status_t","addr":41,
                "target":"struct packed{logic uie;logic mie;logic upie;logic mpie;11 p::priv_t mpp;logic mprv;}p::s$1"})
    params=[param("fpu",51,0),param("zfinx",52,0),param("pulp",53,0)]
    pw=param("width",54,64,True);pkg.append(pw)
    types=Types({"design":{"members":[{"kind":"Package","name":"p","members":pkg}]}})
    raw={"top.dst":CSR if f==FAMILIES[3] else WORD,"top.st":STATUS,"top.fs":FS,"top.priv":PRIV,
         "top.addr":CSR,"top.bank":BANK,"top.access":"logic","top.word":WORD}
    names=list(raw);symbols={f"{i+1} {x.split('.')[1]}":x for i,x in enumerate(names)}
    def nv(name):
        p="top."+name
        return named(name,names.index(p)+1,raw[p])
    def resolve(owner,e):return symbols.get(e.get("symbol")) if owner=="top" else None
    def guard():
        return {"kind":"BinaryOp","type":"logic","op":"LogicalAnd","left":eq(named("fpu",51,PARAM_TYPE),signed(1)),
                "right":eq(named("zfinx",52,PARAM_TYPE),signed(0))}
    def mem(name,i,typ="logic"):
        return {"kind":"MemberAccess","type":typ,"member":f"{500+i} {name}","value":nv("st")}
    if f==FAMILIES[0]:
        sd=mux(guard(),mux(eq(nv("fs"),named("E3",2003,"20 p::fs_t")),typed(1,1),typed(1,0),"logic[0:0]"),typed(1,0),"logic[0:0]")
        fs=mux(guard(),nv("fs"),named("E0",2000,"20 p::fs_t"),FS)
        rhs=cat(sd,zero(13),mem("mprv",0),zero(2),fs,mem("mpp",1,PRIV),zero(3),mem("mpie",2),
                zero(2),mem("upie",3),mem("mie",4),zero(2),mem("uie",5))
    elif f==FAMILIES[1]:
        rhs=mux(eq(named("width",54,PARAM_TYPE),signed(64)),rng(select(nv("bank"),rng(nv("addr"),4,0),"logic[63:0]"),63,32),zero(32,True))
    elif f==FAMILIES[2]:
        rhs=mux({"kind":"UnaryOp","type":"logic","op":"LogicalNot","operand":named("pulp",53,PARAM_TYPE)},typed(32,0),cat(zero(30),nv("priv")))
    else:
        rhs={"kind":"Conversion","type":CSR,"operand":mux(nv("access"),rng(nv("word"),11,0),zero(12,True),ENC)}
    node=assignment(nv("dst"),rhs)
    obs=observed_members({"node":node},types)
    inv=({"top":None},{str(p["addr"]):("top",p) for p in params})
    return [node,"continuous" if f==FAMILIES[3] else "AlwaysComb","top",types,resolve,
            raw,{k:layout(v) for k,v in raw.items() if layout(v) is not None},inv,{"54":("p",pw)},obs]

@pytest.mark.parametrize("f,expected",tuple(zip(FAMILIES,[(7,25,0,0),(1024,0,32,5),(0,32,0,0),(12,12,2,1)])))
def test_four_contracts(f,expected):
    a=sample(f);before=copy.deepcopy(a[0]);c=expand(*a)
    assert a[0]==before and c["family"]==f
    assert (c["potential_pairs"],c["local_value_records"],c["truth_rows"],len(c["control_coordinates"]))==expected
    assert c["permanent_constant"]=="not_inferred" and c["csr_access_legality"]=="not_proven"
    if f==FAMILIES[0]:
        assert {(p["source_bit"],p["target_bit"]) for p in c["pairs"]}=={(0,17),(1,11),(2,12),(3,7),(4,4),(5,3),(6,0)}
    elif f==FAMILIES[1]:
        assert len(c["choices"])==32
        for i,x in enumerate(c["choices"]):
            assert x["source_packed_indices"]==[i]
            assert [(p["source_bit"],p["target_bit"]) for p in x["pairs"]]==[(32+j,j) for j in range(32)]
    elif f==FAMILIES[2]:
        assert [x["target_bit"] for x in c["local_values"]]==list(range(32))
    else:
        assert c["target"]["declared_encodings"]==[0,1,2748,4095] and c["binary_domain_size"]==4096

@pytest.mark.parametrize("f",FAMILIES)
@pytest.mark.parametrize("bad",["blocking","compound","timing","context","target_tag","target_type"])
def test_common_refusals(f,bad):
    a=sample(f);n=a[0]
    if bad=="blocking":n["isNonBlocking"]=True
    elif bad=="compound":n["op"]="Add"
    elif bad=="timing":n["timingControl"]={}
    elif bad=="context":a[1]="AlwaysFF"
    elif bad=="target_tag":n["left"]["constant"]="0"
    elif bad=="target_type":n["left"]["type"]="logic[30:0]"
    with pytest.raises(Unsupported):expand(*a)

@pytest.mark.parametrize("bad",["guard","fpu_value","zfinx_identity","dirty_value","off_value","zero_literal","member_token","member_order","field_type","inactive_fs_tag"])
def test_status_refusals(bad):
    a=sample(FAMILIES[0]);parts=a[0]["right"]["operands"];sd=parts[0];fs=parts[4]
    if bad=="guard":sd["conditions"][0]["expr"]["op"]="LogicalOr"
    elif bad=="fpu_value":a[7][1]["51"][1]["value"]="1"
    elif bad=="zfinx_identity":sd["conditions"][0]["expr"]["right"]["left"]["symbol"]="99 zfinx"
    elif bad=="dirty_value":sd["left"]["conditions"][0]["expr"]["right"]["symbol"]="2002 E2"
    elif bad=="off_value":fs["right"]["symbol"]="2001 E1"
    elif bad=="zero_literal":parts[1]["value"]="13'd1"
    elif bad=="member_token":parts[2]["member"]="999 mprv"
    elif bad=="member_order":parts[7],parts[9]=parts[9],parts[7]
    elif bad=="field_type":parts[5]["type"]="logic"
    elif bad=="inactive_fs_tag":fs["left"]["constant"]="2'd1"
    with pytest.raises(Unsupported):expand(*a)

@pytest.mark.parametrize("bad",["width_literal","width_decl","width_symbol","high_bit","low_bit","selector_hi","selector_lo","bank_type","enum_alias","zero_branch"])
def test_counter_refusals(bad):
    a=sample(FAMILIES[1]);r=a[0]["right"];c=r["conditions"][0]["expr"];hi=r["left"];read=hi["value"];s=read["selector"]
    if bad=="width_literal":c["right"]["operand"]["value"]="32"
    elif bad=="width_decl":a[8]["54"][1]["value"]="32"
    elif bad=="width_symbol":c["left"]["symbol"]="99 width"
    elif bad=="high_bit":hi["left"]["value"]="62"
    elif bad=="low_bit":hi["right"]["value"]="31"
    elif bad=="selector_hi":s["left"]["value"]="3"
    elif bad=="selector_lo":s["right"]["value"]="1"
    elif bad=="bank_type":a[5]["top.bank"]="logic[15:0][63:0]"
    elif bad=="enum_alias":s["value"]["type"]="99 p::csr_t"
    elif bad=="zero_branch":r["right"]["value"]="32'd1"
    with pytest.raises(Unsupported):expand(*a)

@pytest.mark.parametrize("bad",["parameter","operator","zero","prefix","enum_tag","enum_type"])
def test_privilege_refusals(bad):
    a=sample(FAMILIES[2]);r=a[0]["right"];c=r["conditions"][0]["expr"]
    if bad=="parameter":a[7][1]["53"][1]["value"]="1"
    elif bad=="operator":c["op"]="BitwiseNot"
    elif bad=="zero":r["left"]["operand"]["value"]="32'd1"
    elif bad=="prefix":r["right"]["operands"][0]["value"]="30'd1"
    elif bad=="enum_tag":r["right"]["operands"][1]["constant"]="2'd0"
    elif bad=="enum_type":r["right"]["operands"][1]["type"]=CSR
    with pytest.raises(Unsupported):expand(*a)

@pytest.mark.parametrize("bad",["alias","encoding","duplicate","initializer","guard_type","guard_tag","range_hi","range_lo","zero","conversion_type"])
def test_cast_refusals(bad):
    a=sample(FAMILIES[3]);r=a[0]["right"];mux_=r["operand"];t=a[3].types["30 p::csr_t"];ms=t["members"]
    if bad=="alias":a[3].types[CSR]["target"]="99 p::csr_t"
    elif bad=="encoding":ms[0]["value"]="12'd2"
    elif bad=="duplicate":ms[1]["value"]="12'd0";ms[1]["initializer"]["operand"]["value"]="12'd0"
    elif bad=="initializer":ms[0]["initializer"]["operand"]["type"]="bit[10:0]"
    elif bad=="guard_type":mux_["conditions"][0]["expr"]["type"]="bit"
    elif bad=="guard_tag":mux_["conditions"][0]["expr"]["constant"]="1'b1"
    elif bad=="range_hi":mux_["left"]["left"]["value"]="10"
    elif bad=="range_lo":mux_["left"]["right"]["value"]="1"
    elif bad=="zero":mux_["right"]["value"]="12'd1"
    elif bad=="conversion_type":r["type"]="logic[11:0]"
    with pytest.raises(Unsupported):expand(*a)

@pytest.mark.parametrize("bad",["capture","partial","residual","edge","reason","row_budget","coordinate_budget"])
def test_audit_boundary(monkeypatch,bad):
    import rtlprep.csr_local_candidates as m
    n,context,owner,types,resolver,raw,declared,inv,pkg,obs=sample(FAMILIES[3])
    ast={"node":n};cap={0:(n,owner,False)};residual={0}
    occ={"ast_path":"/node","instance":owner,"context":context,"source":{},"historical_status":"captured","flat_assignment_id":0}
    h={"target":"top.dst","coverage":"partial","edge_count":0,"constant_target_bits":[],"reason":"partial_bit_access"}
    access={"target":"top.dst","target_selection":{"kind":"whole"},"reason":"conversion_width_unproven_or_changed"}
    p=SimpleNamespace(common=lambda *_:({"items":[occ]},residual,{"items":[access]},cap,
        SimpleNamespace(resolve_exact=resolver),raw,declared,inv,{"items":[h]},{0:[]}))
    monkeypatch.setattr(m,"Types",lambda _:types);monkeypatch.setattr(m,"package_bounds",lambda _:pkg)
    assert audit_csr_local(ast,{}, {},_prepared=p)["counts"]["supported"]==1
    if bad=="capture":cap[0]=(copy.deepcopy(n),owner,False)
    elif bad=="partial":cap[0]=(n,owner,True)
    elif bad=="residual":residual.clear()
    elif bad=="edge":h["edge_count"]=1
    elif bad=="reason":access["reason"]="other"
    else:
        monkeypatch.setattr(m,{"row_budget":"MAX_ROWS","coordinate_budget":"MAX_RECORDS"}[bad],0)
        with pytest.raises(ValueError,match="budget"):audit_csr_local(ast,{}, {},_prepared=p)
        return
    assert audit_csr_local(ast,{}, {},_prepared=p)["counts"]["supported"]==0
