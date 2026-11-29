"""Synthetic exact-identity, type, tag, coordinate and budget regressions."""
import copy
import pytest
from rtlprep.array_dependencies import layout, Unsupported
from rtlprep.scalar_control_candidates import expand, parameter_value, runtime_tree, MAX_DEPTH
from rtlprep.shared_capture_preparation import _Preparation

P = "logic signed[31:0]"


def named(n, a, t="logic"):
    return {"kind":"NamedValue", "type":t, "symbol":f"{a} {n}"}


def literal(v, t="int"):
    return {"kind":"IntegerLiteral", "type":t, "value":str(v)}


def conv(v, t=P):
    return {"kind":"Conversion", "type":t,
            "operand":literal(v if t==P else f"1'b{v}", "int" if t==P else "bit[0:0]")}


def binary(op, a, b):
    return {"kind":"BinaryOp", "type":"logic", "op":op, "left":a, "right":b}


def neg(a):
    return {"kind":"UnaryOp","type":"logic","op":"LogicalNot","operand":a}


def mux(cond, yes, no, typ="logic"):
    return {"kind":"ConditionalOp","type":typ,"conditions":[{"expr":cond}],"left":yes,"right":no}


def select(base, i):
    return {"kind":"ElementSelect","type":"logic","value":base,"selector":literal(i)}


def param(n,a,v,init,local=False):
    return {"kind":"Parameter","addr":a,"name":n,"type":P,"value":str(v),
            "isPort":not local,"isLocal":local,"isBody":local,"initializer":init}


def setup(v=0, selected=True):
    root = param("ROOT",10,v,conv(v))
    loc = param("LOC",11,v,mux(binary("Equality",named("ROOT",10,P),conv(1)),conv(1),conv(0),P),True)
    child = param("CFG",12,v,named("LOC",11,P))
    lhs = select(named("dst",1,"logic[3:0]"),2) if selected else named("dst",1)
    dst_type = "logic[3:0]" if selected else "logic"
    rhs = mux(neg(named("CFG",12,P)),conv(0,"logic"),
              binary("LogicalAnd",named("a",2),neg(named("b",3))))
    node = {"kind":"Assignment","type":"logic","isNonBlocking":False,"left":lhs,"right":rhs}
    raw = {"top.u.dst":dst_type,"top.u.a":"logic","top.u.b":"logic",
           "top.u.pc":"logic[31:0]","top.u.data":"logic[31:0]"}
    sigs = {"1 dst":"top.u.dst","2 a":"top.u.a","3 b":"top.u.b",
            "4 pc":"top.u.pc","5 data":"top.u.data"}
    resolve = lambda owner,e: sigs.get(e.get("symbol")) if owner=="top.u" else None
    inv = ({"top":None,"top.u":"top"},{"10":("top",root),"11":("top",loc),"12":("top.u",child)})
    return [node,"continuous","top.u",resolve,raw,{n:layout(t) for n,t in raw.items()},inv]


@pytest.mark.parametrize("v",[0,1])
@pytest.mark.parametrize("selected",[False,True])
def test_config_mux(v,selected):
    args=setup(v,selected)
    before=copy.deepcopy(args[0])
    result=expand(*args)
    bit=2 if selected else 0
    pairs=[{"source":"top.u."+s,"source_bit":0,"target":"top.u.dst","target_bit":bit} for s in ("a","b")]
    assert result["pairs"] == (pairs if v else [])
    assert result["inactive_alternative_pairs"] == ([] if v else pairs)
    assert result["local_values"] == ([] if v else [{"target":"top.u.dst","target_bit":bit,"value":0}])
    assert result["potential_pairs"] == 2*v
    assert result["parameter_proof"]["value"] == 1-v
    assert result["tree"] == {"op":"LogicalAnd","args":[{"leaf":0},{"op":"LogicalNot","args":[{"leaf":1}]}]}
    assert args[0] == before


@pytest.mark.parametrize("width",[1,32])
def test_composed_equality(width):
    a=setup(0,False)
    lhs=named("pc",4,"logic[31:0]")
    rhs=named("data",5,"logic[31:0]")
    if width==1:
        lhs=select(lhs,5); rhs=conv(1,"logic")
    a[0]["right"]=binary("BinaryAnd",named("a",2),binary("Equality",lhs,rhs))
    x=expand(*a)
    assert x["family"]=="logical_comparison"
    assert x["potential_pairs"]==(65 if width==32 else 2)
    assert x["local_values"]==x["inactive_alternative_pairs"]==[]
    assert x["tree"]=={"op":"BinaryAnd","args":[{"leaf":0},{"op":"Equality","width":width,
        "args":[{"leaf":1},{"leaf":2} if width==32 else {"constant":1}]}]}
    expected={("top.u.a",0)}|{("top.u.pc",i) for i in (range(32) if width==32 else [5])}
    if width==32: expected|={("top.u.data",i) for i in range(32)}
    assert {(p["source"],p["source_bit"]) for p in x["pairs"]}==expected


@pytest.mark.parametrize("bad",[
    "nba","context","compound","timing","condition_pattern","condition_tag","reference_tag",
    "wrong_name","wrong_owner","bad_flags","bad_decl_value","bad_init","local_false_branch",
    "local_condition_tag","parent_missing","literal_value","literal_tag","zero_value","zero_tag",
    "runtime_alias","target_alias","runtime_tag","target_dynamic","unknown_signal","wrong_layout",
    "signed_runtime","unsupported_operator","runtime_reference","runtime_budget"])
def test_refusals(bad):
    a=setup()
    node=a[0]; rhs=node["right"]; c=rhs["conditions"][0]["expr"]; ref=c["operand"]
    root,loc,child=[a[6][1][i][1] for i in ("10","11","12")]
    alt=rhs["right"]
    if bad=="nba": node["isNonBlocking"]=True
    elif bad=="context": a[1]="AlwaysFF"
    elif bad=="compound": node["op"]="BinaryAnd"
    elif bad=="timing": node["timingControl"]={}
    elif bad=="condition_pattern": rhs["conditions"][0]["pattern"]={}
    elif bad=="condition_tag": c["constant"]="1'b0"
    elif bad=="reference_tag": ref["constant"]="1"
    elif bad=="wrong_name": ref["symbol"]="12 WRONG"
    elif bad=="wrong_owner": a[6][1]["12"]=("top",child)
    elif bad=="bad_flags": loc["isPort"]=True
    elif bad=="bad_decl_value": loc["value"]="1"
    elif bad=="bad_init": child["initializer"]={"kind":"Call","type":P,"constant":"0"}
    elif bad=="local_false_branch": loc["initializer"]["right"]=conv(1)
    elif bad=="local_condition_tag": loc["initializer"]["conditions"][0]["expr"]["constant"]="1'b1"
    elif bad=="parent_missing": a[6][0]["top.u"]=None
    elif bad=="literal_value": root["initializer"]=conv(2)
    elif bad=="literal_tag": root["initializer"]["constant"]="1"
    elif bad=="zero_value": rhs["left"]=conv(1,"logic")
    elif bad=="zero_tag": rhs["left"]["constant"]="1'b1"
    elif bad=="runtime_alias": alt["right"]=neg(named("a",2))
    elif bad=="target_alias": alt["left"]=copy.deepcopy(node["left"])
    elif bad=="runtime_tag": alt["left"]["constant"]="1'b0"
    elif bad=="target_dynamic": node["left"]["selector"]=named("a",2)
    elif bad=="unknown_signal": alt["left"]["symbol"]="999 a"
    elif bad=="wrong_layout": a[4]["top.u.a"]="logic[2:0]"
    elif bad=="signed_runtime": alt["left"]["type"]="logic signed[0:0]"
    elif bad=="unsupported_operator": alt["op"]="Add"
    elif bad=="runtime_reference":
        old=a[3]; a[3]=lambda owner,e: "top.u.a" if e.get("symbol")=="12 CFG" else old(owner,e)
    elif bad=="runtime_budget":
        for _ in range(MAX_DEPTH+1): rhs["right"]=neg(rhs["right"])
    with pytest.raises(Unsupported): expand(*a)


def test_shared_preparation_rejects_other_objects():
    p=_Preparation.__new__(_Preparation)
    a,b,c={},{},{}
    p.inputs=(a,b,c)
    p.require_inputs(a,b,c)
    with pytest.raises(ValueError,match="identity_disagreement"):
        p.require_inputs({},b,c)


def test_parameter_budget_and_cycle():
    a=setup()
    ref=a[0]["right"]["conditions"][0]["expr"]["operand"]
    with pytest.raises(Unsupported,match="budget"):
        parameter_value(ref,a[2],a[3],a[6],[0])
    with pytest.raises(Unsupported,match="cyclic"):
        parameter_value(ref,a[2],a[3],a[6],[64],seen=frozenset({"12"}))
