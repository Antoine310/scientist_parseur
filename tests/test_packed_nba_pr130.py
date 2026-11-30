"""Synthetic whole-process admission, priority, holds, identity and refusals."""
import copy
import pytest
import rtlprep.packed_nba_transition as m
from rtlprep.array_dependencies import Unsupported

WORD="logic[31:0]"
PACKED="logic[1:0][31:0]"

def name(n,t="logic"):
    return {"kind":"NamedValue","type":t,"symbol":n}

def lit(v):
    return {"kind":"IntegerLiteral","type":"int","value":str(v)}

def conv(v,n):
    return {"kind":"Conversion","type":"logic" if n==1 else WORD,
            "operand":{"kind":"IntegerLiteral","type":f"bit[{n-1}:0]","value":f"{n}'d{v}"}}

def select(n,t,i,typ):
    return {"kind":"ElementSelect","type":typ,"value":name(n,t),"selector":lit(i)}

def cond(e,yes,no=None):
    x={"kind":"Conditional","conditions":[{"expr":e}],"check":"None","ifTrue":yes}
    if no is not None: x["ifFalse"]=no
    return x

def eq(e,v):
    return {"kind":"BinaryOp","type":"logic","op":"Equality","left":e,"right":conv(v,1)}

def seq(*xs):
    return {"kind":"List","list":list(xs)}

def setup(exclusive=False,reverse=False):
    def nba(rhs):
        return {"kind":"ExpressionStatement","expr":{"kind":"Assignment","type":WORD,
            "isNonBlocking":True,"left":select("mem",PACKED,1,WORD),"right":rhs}}
    reset,a,b=nba(conv(0,32)),nba(name("a",WORD)),nba(name("b",WORD))
    ca,cb=eq(select("ea","logic[1:0]",1,"logic"),1),eq(select("eb","logic[1:0]",1,"logic"),1)
    if reverse: a,b,ca,cb=b,a,cb,ca
    stmt=cond(ca,a,cond(cb,b)) if exclusive else seq(cond(ca,a),cond(cb,b))
    root=cond(eq(name("rst"),0),reset,stmt)
    events=[{"kind":"SignalEvent","edge":"PosEdge","expr":name("clk")},
            {"kind":"SignalEvent","edge":"NegEdge","expr":name("rst")}]
    proc={"kind":"ProceduralBlock","procedureKind":"AlwaysFF","body":
        {"kind":"Timed","timing":{"kind":"EventList","events":events},"stmt":root}}
    raw={"t."+n:typ for n,typ in {"mem":PACKED,"a":WORD,"b":WORD,"ea":"logic[1:0]",
         "eb":"logic[1:0]","rst":"logic","clk":"logic"}.items()}
    resolve=lambda e:("t."+e["symbol"]) if "t."+e.get("symbol","") in raw else None
    sites={id(s["expr"]):{"ast_path":f"/site/{i}","flat_assignment_id":i,"source":None}
           for i,s in enumerate((reset,a,b))}
    return [proc,resolve,raw,"t.mem",{},sites],(reset,a,b,root,ca,cb,events)

@pytest.mark.parametrize("exclusive",[False,True])
@pytest.mark.parametrize("reverse",[False,True])
def test_priority(exclusive,reverse):
    args,_=setup(exclusive,reverse)
    before=copy.deepcopy(args[0]);r=m.process_model(*args)
    assert args[0]==before
    assert r["outer_index"]==1 and r["bits_lsb_first"]==list(range(32))
    assert len(r["truth_table"])==8
    assert r["guard_coordinates"]==[{"signal":"t.ea","bit":1},{"signal":"t.eb","bit":1},{"signal":"t.rst","bit":0}]
    for row in r["truth_table"]:
        ea,eb,rst=row["levels"];act=row["action"]
        if not rst: assert act["kind"]=="local_zero"
        elif not (ea or eb): assert act=={"kind":"local_hold"}
        else:
            winner=("a" if exclusive!=reverse else "b") if ea and eb else ("a" if ea else "b")
            assert act["source"]=="t."+winner
            assert act["bits_lsb_first"]==list(range(32))
        n=2 if rst and ea and eb and not exclusive else 0 if rst and not(ea or eb) else 1
        assert len(row["ordered_writes"])==n
        assert len(row["overwritten_writes"])==max(0,n-1)
    assert r["guaranteed_cycles"] is None

@pytest.mark.parametrize("bad",[
    "blocking","delayed","compound","context","wrong_shape","wrong_width","unknown_source",
    "tagged_guard","tagged_selector","dynamic_selector","out_of_range","nonzero_reset",
    "different_lane","extra_site","missing_site","unknown_statement","parallel_block",
    "same_event","event_iff","unknown_guard"])
def test_refusals(bad):
    args,(reset,a,b,root,ca,cb,events)=setup()
    aa=a["expr"];lhs=aa["left"]
    if bad=="blocking": aa["isNonBlocking"]=False
    elif bad=="delayed": aa["timingControl"]={}
    elif bad=="compound": aa["op"]="Add"
    elif bad=="context": args[0]["procedureKind"]="Always"
    elif bad=="wrong_shape": args[2]["t.mem"]="logic[1:0][15:0]"
    elif bad=="wrong_width": aa["right"]["type"]="logic[15:0]"
    elif bad=="unknown_source": aa["right"]["symbol"]="unknown"
    elif bad=="tagged_guard": ca["constant"]="1'b1"
    elif bad=="tagged_selector": lhs["selector"]["constant"]="0"
    elif bad=="dynamic_selector": lhs["selector"]=name("ea","logic[1:0]")
    elif bad=="out_of_range": lhs["selector"]=lit(2)
    elif bad=="nonzero_reset": reset["expr"]["right"]=conv(1,32)
    elif bad=="different_lane": lhs["selector"]=lit(0)
    elif bad=="extra_site": args[5][999]={"ast_path":"/extra","flat_assignment_id":999,"source":None}
    elif bad=="missing_site": del args[5][id(aa)]
    elif bad=="unknown_statement": root["ifFalse"]["list"].append({"kind":"Call"})
    elif bad=="parallel_block": root["ifFalse"]={"kind":"Block","blockKind":"Parallel","body":root["ifFalse"]}
    elif bad=="same_event": events[1]["expr"]=name("clk")
    elif bad=="event_iff": events[0]["iffCondition"]=name("rst")
    elif bad=="unknown_guard": ca["op"]="GreaterThan"
    with pytest.raises(Unsupported): m.process_model(*args)

@pytest.mark.parametrize("budget",["MAX_STATEMENTS","MAX_GUARDS","MAX_WRITES"])
def test_budgets(monkeypatch,budget):
    args,_=setup()
    monkeypatch.setattr(m,budget,0)
    with pytest.raises(Unsupported,match="budget"): m.process_model(*args)

def generate_chain():
    param={"kind":"Parameter","addr":123,"name":"i","type":"integer","value":"1",
           "isLocal":True,"isPort":False,"isBody":True}
    return [("/i",{"kind":"Instance"}),("/a",{"kind":"GenerateBlockArray","loopVariable":"99 i"}),
            ("/b",{"kind":"GenerateBlock","members":[param]})]

def test_generate_selector():
    c=m.local_constants(generate_chain())
    assert m.selector({"kind":"NamedValue","type":"integer","symbol":"123 i","constant":"1"},c,1)==1
    with pytest.raises(Unsupported): m.selector({"kind":"NamedValue","type":"integer","symbol":"999 i","constant":"1"},c,1)

@pytest.mark.parametrize("bad",["wrong_name","inactive","bad_value","unknown_loop"])
def test_generate_refusal(bad):
    ch=generate_chain()
    if bad=="wrong_name": ch[-1][1]["members"][0]["name"]="j"
    elif bad=="inactive": ch[-1][1]["isUninstantiated"]=True
    elif bad=="bad_value": ch[-1][1]["members"][0]["value"]="1'bx"
    else: ch[1][1]["loopVariable"]="i"
    with pytest.raises(Unsupported): m.local_constants(ch)
