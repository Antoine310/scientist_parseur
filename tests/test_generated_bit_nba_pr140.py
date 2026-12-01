"""Exact generated selector identity, event-local reset and explicit refusals."""
import copy
import pytest
from rtlprep.array_dependencies import Unsupported,layout
from rtlprep.generated_bit_nba_candidates import expand
from rtlprep.walker_exclusion_audit import ancestors
from test_selection_composition_pr129 import named,assignment,select

def sample(bit=2):
    raw={"top.q":"logic[31:0]","top.d":"logic[31:0]","top.clk":"logic","top.rst_n":"logic"}
    symbols={"1 q":"top.q","2 d":"top.d","3 clk":"top.clk","4 rst_n":"top.rst_n"}
    s=named("i",8,"integer");s["constant"]=str(bit)
    lhs=select(named("q",1,"logic[31:0]"),copy.deepcopy(s))
    rhs=select(named("d",2,"logic[31:0]"),copy.deepcopy(s))
    n=assignment(lhs,rhs);n["isNonBlocking"]=True
    r=assignment(copy.deepcopy(lhs),{"kind":"Conversion","type":"logic",
        "operand":{"kind":"IntegerLiteral","type":"bit[0:0]","value":"1'b1"}});r["isNonBlocking"]=True
    stmt={"kind":"Conditional","conditions":[{"expr":{"kind":"UnaryOp","type":"logic","op":"LogicalNot","operand":named("rst_n",4)}}],
          "ifTrue":{"kind":"ExpressionStatement","expr":r},"ifFalse":{"kind":"ExpressionStatement","expr":n}}
    p={"kind":"ProceduralBlock","procedureKind":"AlwaysFF","body":{"kind":"Timed",
        "timing":{"kind":"EventList","events":[{"kind":"SignalEvent","edge":"PosEdge","expr":named("clk",3)},
            {"kind":"SignalEvent","edge":"NegEdge","expr":named("rst_n",4)}]},"stmt":stmt}}
    decl={"kind":"Parameter","addr":8,"name":"i","type":"integer","isLocal":True,"isPort":False,"isBody":True,"value":str(bit)}
    branch={"kind":"GenerateBlock","name":"impl","isUninstantiated":False,"members":[p]}
    it={"kind":"GenerateBlock","name":"","isUninstantiated":False,"members":[decl,branch]}
    arr={"kind":"GenerateBlockArray","loopVariable":"7 i","members":[it]}
    ast={"design":{"members":[{"kind":"Instance","name":"top","body":{"members":[arr]}}]}}
    path="/design/members/0/body/members/0/members/0/members/1/members/0/body/stmt/ifFalse/expr"
    return ast,path,n,r,decl,it,branch,arr,p,lambda e:symbols.get(e.get("symbol")),raw,{k:layout(v) for k,v in raw.items()}

@pytest.mark.parametrize("bit",[0,2,3,31])
def test_local_event(bit):
    a,path,n,_,_,_,_,_,_,resolve,raw,declared=sample(bit)
    before=copy.deepcopy(a);c=expand(n,ancestors(a,path),resolve,raw,declared)
    assert a==before and c["bit"]==bit and c["generate_scope"]["value"]==bit
    assert c["pairs"]==[{"source":"top.d","source_bit":bit,"target":"top.q","target_bit":bit,"role":"event_local_sampled_copy"}]
    assert [r["scheduled_value"] for r in c["truth_table"]]==[1,1,0,1]
    assert c["guaranteed_cycles"] is None and c["global_writer_completeness"]=="not_proven"

@pytest.mark.parametrize("bad",["blocking","compound","timing","source_tag","target_type","selector_tag",
    "selector_identity","parameter_type","parameter_value","parameter_local","parameter_port","parameter_body",
    "loop_identity","inactive_iteration","inactive_branch","unnamed_branch","duplicate_parameter","branch_parameter",
    "process_type","event_edge","event_iff","event_signal","guard_operator","guard_signal","reset_blocking",
    "reset_bit","reset_value","reset_tag","opaque_body","source_overlap"])
def test_refusals(bad):
    a,path,n,r,d,it,b,arr,p,resolve,raw,declared=sample()
    e=p["body"]["timing"]["events"];cond=p["body"]["stmt"]["conditions"][0]["expr"]
    if bad=="blocking":n["isNonBlocking"]=False
    elif bad=="compound":n["op"]="Add"
    elif bad=="timing":n["timingControl"]={}
    elif bad=="source_tag":n["right"]["constant"]="1'b1"
    elif bad=="target_type":n["left"]["value"]["type"]="logic[30:0]"
    elif bad=="selector_tag":n["right"]["selector"]["constant"]="3"
    elif bad=="selector_identity":n["right"]["selector"]["symbol"]="9 i"
    elif bad=="parameter_type":d["type"]="int"
    elif bad=="parameter_value":d["value"]="32"
    elif bad=="parameter_local":d["isLocal"]=False
    elif bad=="parameter_port":d["isPort"]=True
    elif bad=="parameter_body":d["isBody"]=False
    elif bad=="loop_identity":arr["loopVariable"]="8 i"
    elif bad=="inactive_iteration":it["isUninstantiated"]=True
    elif bad=="inactive_branch":b["isUninstantiated"]=True
    elif bad=="unnamed_branch":b["name"]=""
    elif bad=="duplicate_parameter":it["members"].append(copy.deepcopy(d))
    elif bad=="branch_parameter":b["members"].append(copy.deepcopy(d))
    elif bad=="process_type":p["procedureKind"]="AlwaysComb"
    elif bad=="event_edge":e[1]["edge"]="PosEdge"
    elif bad=="event_iff":e[0]["iffCondition"]={}
    elif bad=="event_signal":e[1]["expr"]=named("clk",3)
    elif bad=="guard_operator":cond["op"]="BitwiseNot"
    elif bad=="guard_signal":cond["operand"]=named("clk",3)
    elif bad=="reset_blocking":r["isNonBlocking"]=False
    elif bad=="reset_bit":r["left"]["selector"]["constant"]="1"
    elif bad=="reset_value":r["right"]["operand"]["value"]="1'b0"
    elif bad=="reset_tag":r["right"]["constant"]="1'b0"
    elif bad=="opaque_body":p["body"]["stmt"]["ifTrue"]["kind"]="Timed"
    elif bad=="source_overlap":n["right"]["value"]=copy.deepcopy(n["left"]["value"])
    with pytest.raises(Unsupported):expand(n,ancestors(a,path),resolve,raw,declared)

@pytest.mark.parametrize("value,admitted",[(1,True),(0,False),(3,False)])
def test_wide_reset_conversion(value,admitted):
    a,path,n,r,_,_,_,_,_,resolve,raw,declared=sample()
    r["right"]={"kind":"Conversion","type":"logic","operand":{"kind":"Conversion","type":"logic[31:0]",
        "operand":{"kind":"IntegerLiteral","type":"bit[31:0]","value":f"32'd{value}"}}}
    if admitted:
        c=expand(n,ancestors(a,path),resolve,raw,declared)
        assert c["reset_value"]==1 and [x["scheduled_value"] for x in c["truth_table"]]==[1,1,0,1]
    else:
        with pytest.raises(Unsupported,match="unproven_reset_one"):
            expand(n,ancestors(a,path),resolve,raw,declared)
