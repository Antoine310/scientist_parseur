"""Exact identity/type checks; branch-local oracle, no name-based admission."""
import copy
import pytest
from rtlprep.array_dependencies import Unsupported,layout
from rtlprep.signed_word_mux_candidates import expand,audit_signed_word_mux
from rtlprep.typed_layout import Types
from test_selection_composition_pr129 import named,literal,assignment

WORD="logic[31:0]"
WIDE="logic[63:0]"
SIGNED="logic signed[63:0]"
ENUM="11 p::e_t"

def sample(code=38):
    m=[]
    for i,v in enumerate((0,code)):
        value=f"7'b{v:b}"
        m.append({"kind":"EnumValue","name":f"E{i}","addr":20+i,"value":value,
                  "initializer":{"kind":"Conversion","type":"logic[6:0]","operand":
                                 {"kind":"IntegerLiteral","type":"bit[6:0]","value":value}}})
    types=Types({"design":{"members":[{"kind":"Package","name":"p","members":[
         {"kind":"EnumType","name":"e_t","addr":10,"baseType":"logic[6:0]","members":m},
         {"kind":"TypeAlias","name":"e_t","addr":11,"target":"10 p::e_t"}]}]}})
    raw={"top.dst":WIDE,"top.word":WORD,"top.gate":"logic","top.enum":ENUM,"top.other":WORD}
    symbols={"1 dst":"top.dst","2 word":"top.word","3 gate":"top.gate","4 enum":"top.enum","5 other":"top.other"}
    def word():return named("word",2,WORD)
    def cat(*parts,typ=WIDE):return {"kind":"Concatenation","type":typ,"operands":list(parts)}
    sel={"kind":"ElementSelect","type":"logic","value":word(),"selector":literal(31)}
    gate={"kind":"BinaryOp","type":"logic","op":"BinaryAnd","left":named("gate",3),"right":sel}
    rep={"kind":"Replication","type":WORD,"count":literal(32),"concat":cat(gate,typ="logic[0:0]")}
    call={"kind":"Call","type":SIGNED,"subroutine":"$signed","arguments":[cat(rep,word())]}
    cond={"kind":"BinaryOp","type":"logic","op":"Equality","left":named("enum",4,ENUM),
          "right":named("E1",21,"10 p::e_t")}
    rhs={"kind":"ConditionalOp","type":WIDE,"conditions":[{"expr":cond}],"left":cat(word(),word()),
         "right":{"kind":"Conversion","type":WIDE,"operand":call}}
    return [assignment(named("dst",1,WIDE),rhs),"continuous",types,lambda e:symbols.get(e.get("symbol")),
            raw,{k:layout(v) for k,v in raw.items() if layout(v) is not None}]

@pytest.mark.parametrize("code",[38,127])
def test_local_models(code):
    a=sample(code);before=copy.deepcopy(a[0]);c=expand(*a)
    assert a[0]==before and c["enum_guard"]["matched_encodings"]==[code]
    assert c["potential_pairs"]==160 and c["truth_rows"]==4
    x,y=c["branches"]
    assert x["enum_matches"] is True and y["enum_matches"] is False
    assert [(p["source"],p["source_bit"],p["target_bit"],p["role"]) for p in x["pairs"]]==[
        ("top.word",i%32,i,"positional") for i in range(64)]
    assert [(p["source"],p["source_bit"],p["target_bit"],p["role"]) for p in y["pairs"]]==[
        ("top.word",i,i,"positional") for i in range(32)]+[
        (s,b,i,"gated_sign_input") for i in range(32,64) for s,b in (("top.gate",0),("top.word",31))]
    assert y["logic"]["truth_table"]==[{"levels":[0,0],"value":0},{"levels":[0,1],"value":0},
                                       {"levels":[1,0],"value":0},{"levels":[1,1],"value":1}]
    assert y["logic"]["target_bits_lsb_first"]==list(range(32,64))
    assert x["logic"] is None

@pytest.mark.parametrize("bad",["context","nba","timing","compound","target_type","target_tag",
    "condition_pattern","enum_symbol","enum_encoding","enum_type","enum_runtime_tag",
    "duplicate_word","false_word","sign_base","sign_bit","sign_dynamic","sign_tag",
    "call_name","call_type","call_arity","conversion_type","conversion_tag",
    "rep_count","rep_type","rep_concat_type","gate_op","gate_type","raw_type",
    "declared_layout","word_tag"])
def test_refusals(bad):
    a=sample();node=a[0];r=node["right"];cond=r["conditions"][0]["expr"]
    conv=r["right"];call=conv["operand"];cat=call["arguments"][0];rep=cat["operands"][0]
    gate=rep["concat"]["operands"][0];sign=gate["right"]
    if bad=="context":a[1]="AlwaysComb"
    elif bad=="nba":node["isNonBlocking"]=True
    elif bad=="timing":node["timingControl"]={}
    elif bad=="compound":node["op"]="Add"
    elif bad=="target_type":node["left"]["type"]=WORD
    elif bad=="target_tag":node["left"]["constant"]="64'd0"
    elif bad=="condition_pattern":r["conditions"][0]["pattern"]={}
    elif bad=="enum_symbol":cond["right"]["symbol"]="99 E1"
    elif bad=="enum_encoding":cond["right"]["constant"]="7'd39"
    elif bad=="enum_type":cond["right"]["type"]="12 p::e_t"
    elif bad=="enum_runtime_tag":cond["left"]["constant"]="7'd38"
    elif bad=="duplicate_word":r["left"]["operands"][0]=named("other",5,WORD)
    elif bad=="false_word":cat["operands"][1]=named("other",5,WORD)
    elif bad=="sign_base":sign["value"]=named("other",5,WORD)
    elif bad=="sign_bit":sign["selector"]=literal(30)
    elif bad=="sign_dynamic":sign["selector"]=named("gate",3)
    elif bad=="sign_tag":sign["constant"]="1'b1"
    elif bad=="call_name":call["subroutine"]="$unsigned"
    elif bad=="call_type":call["type"]="logic signed[31:0]"
    elif bad=="call_arity":call["arguments"].append(copy.deepcopy(cat))
    elif bad=="conversion_type":conv["type"]="logic[31:0]"
    elif bad=="conversion_tag":conv["constant"]="64'd0"
    elif bad=="rep_count":rep["count"]=literal(31)
    elif bad=="rep_type":rep["type"]="logic[30:0]"
    elif bad=="rep_concat_type":rep["concat"]["type"]="logic"
    elif bad=="gate_op":gate["op"]="BinaryOr"
    elif bad=="gate_type":gate["type"]="bit"
    elif bad=="raw_type":a[4]["top.word"]="logic[30:0]"
    elif bad=="declared_layout":a[5]["top.word"]=layout("logic[30:0]")
    elif bad=="word_tag":r["left"]["operands"][1]["constant"]="32'd0"
    with pytest.raises(Unsupported):expand(*a)

@pytest.mark.parametrize("bad",["capture","edge","row_budget","coordinate_budget"])
def test_audit_boundary(monkeypatch,bad):
    from types import SimpleNamespace
    import rtlprep.signed_word_mux_candidates as m
    node,context,types,resolve,raw,declared=sample()
    ast={"node":node};idx={};graph={}
    occ={"ast_path":"/node","instance":"top","context":context,"source":{},
         "historical_status":"captured","flat_assignment_id":0}
    cap={0:(node,"top",False)}
    hist={"target":"top.dst","coverage":"partial","edge_count":0,"constant_target_bits":[]}
    p=SimpleNamespace(common=lambda *_:({"items":[occ]},{0},{"items":[{"target_selection":{"kind":"whole"}}]},cap,
        SimpleNamespace(resolve_exact=lambda owner,e:resolve(e)),raw,declared,None,{"items":[hist]},{0:[]}))
    monkeypatch.setattr(m,"Types",lambda _:types)
    assert audit_signed_word_mux(ast,idx,graph,_prepared=p)["counts"]["supported"]==1
    if bad=="capture":cap[0]=(copy.deepcopy(node),"top",False)
    elif bad=="edge":hist["edge_count"]=1
    else:
        monkeypatch.setattr(m,{"row_budget":"MAX_ROWS","coordinate_budget":"MAX_COORDINATES"}[bad],0)
        with pytest.raises(ValueError,match="budget"):audit_signed_word_mux(ast,idx,graph,_prepared=p)
        return
    assert audit_signed_word_mux(ast,idx,graph,_prepared=p)["counts"]["supported"]==0
