"""Exact endpoint identities, guarded zero, positional copies and refusals."""
import copy
import pytest
from rtlprep.array_dependencies import Unsupported,layout
from rtlprep.masked_word_mux_candidates import expand,audit_masked_word_mux
from test_selection_composition_pr129 import named,literal,assignment

WORD="logic[31:0]"
SIGNED="logic signed[31:0]"

def sample():
    raw={"top.dst":WORD,"top.a":WORD,"top.b":WORD,"top.sel":"logic","top.img":"logic"}
    symbols={"1 dst":"top.dst","2 a":"top.a","3 b":"top.b","4 sel":"top.sel","5 img":"top.img"}
    inv={"kind":"UnaryOp","type":"logic","op":"BitwiseNot","operand":named("img",5)}
    rep={"kind":"Replication","type":WORD,"count":literal(32),
         "concat":{"kind":"Concatenation","type":"logic[0:0]","operands":[inv]}}
    masked={"kind":"BinaryOp","type":WORD,"op":"BinaryAnd","left":named("a",2,WORD),"right":rep}
    call={"kind":"Call","type":SIGNED,"subroutine":"$signed","arguments":[named("b",3,WORD)]}
    mux={"kind":"ConditionalOp","type":WORD,"conditions":[{"expr":named("sel",4)}],
         "left":masked,"right":{"kind":"Conversion","type":WORD,"operand":call}}
    return [assignment(named("dst",1,WORD),mux),"continuous",lambda e:symbols.get(e.get("symbol")),
            raw,{k:layout(v) for k,v in raw.items()}]

@pytest.mark.parametrize("s,i,branch",[(0,0,"signed_copy"),(0,1,"signed_copy"),(1,0,"masked_copy"),(1,1,"masked_zero")])
def test_local_models(s,i,branch):
    a=sample();before=copy.deepcopy(a[0]);c=expand(*a)
    assert a[0]==before and c["potential_pairs"]==64 and c["local_value_records"]==32
    assert c["control_coordinates"]==[{"signal":"top.sel","bit":0},{"signal":"top.img","bit":0}]
    assert c["truth_table"][2*s+i]=={"levels":[s,i],"branch":branch}
    selected=[b for b in c["branches"] if [s,i] in b["guard_levels"]]
    assert len(selected)==1 and selected[0]["name"]==branch
    b=selected[0]
    if branch=="masked_zero":
        assert b["pairs"]==[] and b["local_values"]==[{"target":"top.dst","target_bit":k,"value":0} for k in range(32)]
    else:
        source="top.b" if branch=="signed_copy" else "top.a"
        assert b["local_values"]==[] and b["pairs"]==[{"source":source,"source_bit":k,"target":"top.dst","target_bit":k,"role":"positional"} for k in range(32)]
    assert c["permanent_constant"]=="not_inferred"

@pytest.mark.parametrize("bad",["context","nba","compound","timing","target_type","target_tag","mux_tag",
    "condition_pattern","condition_symbol","condition_type","condition_tag","and_op","and_type","and_tag",
    "word_tag","rep_count","rep_count_tag","rep_type","rep_tag","concat_type","concat_arity","not_op",
    "not_type","not_tag","image_symbol","image_alias","conversion_type","conversion_tag",
    "call_name","call_type","call_arity","call_tag","data_alias","target_alias","raw_type","declared_layout"])
def test_refusals(bad):
    a=sample();n=a[0];r=n["right"];cond=r["conditions"][0]["expr"];masked=r["left"];rep=masked["right"]
    cat=rep["concat"];inv=cat["operands"][0];conv=r["right"];call=conv["operand"]
    if bad=="context":a[1]="AlwaysComb"
    elif bad=="nba":n["isNonBlocking"]=True
    elif bad=="compound":n["op"]="Add"
    elif bad=="timing":n["timingControl"]={}
    elif bad=="target_type":n["left"]["type"]="logic[30:0]"
    elif bad=="target_tag":n["left"]["constant"]="32'd0"
    elif bad=="mux_tag":r["constant"]="32'd0"
    elif bad=="condition_pattern":r["conditions"][0]["pattern"]={}
    elif bad=="condition_symbol":cond["symbol"]="99 sel"
    elif bad=="condition_type":cond["type"]="bit"
    elif bad=="condition_tag":cond["constant"]="1'b1"
    elif bad=="and_op":masked["op"]="BinaryOr"
    elif bad=="and_type":masked["type"]="logic[30:0]"
    elif bad=="and_tag":masked["constant"]="32'd0"
    elif bad=="word_tag":masked["left"]["constant"]="32'd0"
    elif bad=="rep_count":rep["count"]=literal(31)
    elif bad=="rep_count_tag":rep["count"]["constant"]="31"
    elif bad=="rep_type":rep["type"]="logic[30:0]"
    elif bad=="rep_tag":rep["constant"]="32'd0"
    elif bad=="concat_type":cat["type"]="logic"
    elif bad=="concat_arity":cat["operands"].append(copy.deepcopy(inv))
    elif bad=="not_op":inv["op"]="LogicalNot"
    elif bad=="not_type":inv["type"]="bit"
    elif bad=="not_tag":inv["constant"]="1'b0"
    elif bad=="image_symbol":inv["operand"]["symbol"]="99 img"
    elif bad=="image_alias":inv["operand"]=copy.deepcopy(cond)
    elif bad=="conversion_type":conv["type"]="logic[30:0]"
    elif bad=="conversion_tag":conv["constant"]="32'd0"
    elif bad=="call_name":call["subroutine"]="$unsigned"
    elif bad=="call_type":call["type"]="logic signed[63:0]"
    elif bad=="call_arity":call["arguments"].append(copy.deepcopy(call["arguments"][0]))
    elif bad=="call_tag":call["constant"]="32'd0"
    elif bad=="data_alias":call["arguments"][0]=copy.deepcopy(masked["left"])
    elif bad=="target_alias":call["arguments"][0]=copy.deepcopy(n["left"])
    elif bad=="raw_type":a[3]["top.a"]="logic[30:0]"
    elif bad=="declared_layout":a[4]["top.a"]=layout("logic[30:0]")
    with pytest.raises(Unsupported):expand(*a)

@pytest.mark.parametrize("bad",["capture","partial_context","residual","edge","reason","row_budget","coordinate_budget"])
def test_audit_boundary(monkeypatch,bad):
    from types import SimpleNamespace
    import rtlprep.masked_word_mux_candidates as m
    n,context,resolve,raw,declared=sample()
    ast={"node":n};occ={"ast_path":"/node","instance":"top","context":context,"source":{},
                       "historical_status":"captured","flat_assignment_id":0}
    cap={0:(n,"top",False)};residual={0}
    h={"target":"top.dst","coverage":"partial","edge_count":0,"constant_target_bits":[],"reason":"partial_bit_access"}
    access={"target":"top.dst","target_selection":{"kind":"whole"},"reason":"unsupported_rhs_ConditionalOp"}
    p=SimpleNamespace(common=lambda *_:({"items":[occ]},residual,{"items":[access]},cap,
        SimpleNamespace(resolve_exact=lambda owner,e:resolve(e)),raw,declared,None,{"items":[h]},{0:[]}))
    assert audit_masked_word_mux(ast,{}, {},_prepared=p)["counts"]["supported"]==1
    if bad=="capture":cap[0]=(copy.deepcopy(n),"top",False)
    elif bad=="partial_context":cap[0]=(n,"top",True)
    elif bad=="residual":residual.clear()
    elif bad=="edge":h["edge_count"]=1
    elif bad=="reason":access["reason"]="other"
    else:
        monkeypatch.setattr(m,{"row_budget":"MAX_ROWS","coordinate_budget":"MAX_COORDINATES"}[bad],0)
        with pytest.raises(ValueError,match="budget"):audit_masked_word_mux(ast,{}, {},_prepared=p)
        return
    assert audit_masked_word_mux(ast,{}, {},_prepared=p)["counts"]["supported"]==0
