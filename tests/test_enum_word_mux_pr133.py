"""Exact enum identities, local branches and explicit unsupported boundaries."""
import copy
import pytest
from rtlprep.array_dependencies import Unsupported,layout
from rtlprep.enum_word_mux_candidates import expand,audit_enum_word_mux
from test_selection_composition_pr129 import setup,named,literal,assignment

WORD="logic[31:0]"
ENUM="11 p::e_t"

def mux(test,a,b):
    return {"kind":"ConditionalOp","type":WORD,"conditions":[{"expr":test}],"left":a,"right":b}

def compare(code=1):
    return {"kind":"BinaryOp","op":"Equality","type":"logic",
            "left":named("enum",6,ENUM),"right":named(f"E{code}",20+code,"10 p::e_t")}

def sel(base,hi,lo):
    return {"kind":"RangeSelect","selectionKind":"Simple","type":f"logic[{hi}:{lo}]",
            "value":base,"left":literal(hi),"right":literal(lo)}

def concat(a,b):
    return {"kind":"Concatenation","type":WORD,"operands":[a,b]}

def sample(family):
    _,_,types,_,raw,_=setup("enum")
    raw.update({"top.dst":WORD,"top.a":WORD,"top.b":WORD,"top.neg":WORD})
    symbols={"1 dst":"top.dst","2 gate":"top.gate","6 enum":"top.enum",
             "7 a":"top.a","8 b":"top.b","9 neg":"top.neg"}
    a=named("a",7,WORD);b=named("b",8,WORD);neg=named("neg",9,WORD);gate=named("gate",2)
    if family=="nested":
        rhs=mux(compare(),neg,mux(gate,concat(sel(b,15,0),sel(a,31,16)),copy.deepcopy(a)))
    elif family=="zero":
        test={"kind":"BinaryOp","type":"logic","op":"LogicalOr","left":compare(1),"right":compare(2)}
        rhs=mux(test,concat({"kind":"IntegerLiteral","type":"bit[0:0]","value":"1'b0"},sel(a,31,1)),
                {"kind":"UnbasedUnsizedIntegerLiteral","type":WORD,"value":"32'd0"})
    else:
        rhs=mux(compare(),a,{"kind":"Replication","type":WORD,"count":literal(32),
                "concat":{"kind":"Concatenation","type":"logic[0:0]","operands":[gate]}})
    return [assignment(named("dst",1,WORD),rhs),"continuous",types,lambda e:symbols.get(e.get("symbol")),raw,
            {k:layout(v) for k,v in raw.items() if layout(v) is not None}]

@pytest.mark.parametrize("family,pairs,zeros,n",[("nested",96,0,3),("zero",31,33,2),("rep",64,0,2)])
def test_exact_branches(family,pairs,zeros,n):
    args=sample(family);before=copy.deepcopy(args[0]);c=expand(*args)
    assert c["potential_pairs"]==pairs and c["local_values"]==zeros and len(c["branches"])==n
    assert args[0]==before and c["enum_guard"]["matched_encodings"]==([1,2] if family=="zero" else [1])
    for b in c["branches"]:
        assert sorted(x["target_bit"] for x in b["pairs"]+b["local_values"])==list(range(32))
    if family=="nested":
        assert [(p["source"],p["source_bit"]) for p in c["branches"][1]["pairs"]]==(
            [("top.a",i) for i in range(16,32)]+[("top.b",i) for i in range(16)])
    elif family=="zero":
        assert c["branches"][0]["local_values"]==[{"target":"top.dst","target_bit":31,"value":0}]
        assert [p["source_bit"] for p in c["branches"][0]["pairs"]]==list(range(1,32))
    else: assert [(p["source"],p["source_bit"]) for p in c["branches"][1]["pairs"]]==[("top.gate",0)]*32

@pytest.mark.parametrize("bad",["context","nba","timing","compound","target_type","guard_tag",
    "wrong_symbol","wrong_enum_type","wrong_encoding","mixed_signal","wrong_operator","duplicate_compare",
    "nonzero_prefix","nonzero_default","unknown_literal","range_bound","range_dynamic","range_kind",
    "concat_type","runtime_tag","target_overlap","nested_alias","rep_count","rep_type"])
def test_refusals(bad):
    f="nested" if bad=="nested_alias" else "rep" if bad.startswith("rep_") else "zero"
    args=sample(f);node=args[0];rhs=node["right"];test=rhs["conditions"][0]["expr"]
    eq=test["left"] if f=="zero" else test
    if bad=="context":args[1]="AlwaysFF"
    elif bad=="nba":node["isNonBlocking"]=True
    elif bad=="timing":node["timingControl"]={}
    elif bad=="compound":node["op"]="Add"
    elif bad=="target_type":node["left"]["type"]="logic[30:0]"
    elif bad=="guard_tag":test["constant"]="1'b1"
    elif bad=="wrong_symbol":eq["right"]["symbol"]="99 E1"
    elif bad=="wrong_enum_type":eq["right"]["type"]="12 p::e_t"
    elif bad=="wrong_encoding":eq["right"]["constant"]="2'b11"
    elif bad=="mixed_signal":test["right"]["left"]["symbol"]="999 enum"
    elif bad=="wrong_operator":eq["op"]="Inequality"
    elif bad=="duplicate_compare":test["right"]=copy.deepcopy(test["left"])
    elif bad=="nonzero_prefix":rhs["left"]["operands"][0]["value"]="1'b1"
    elif bad=="nonzero_default":rhs["right"]["value"]="32'd1"
    elif bad=="unknown_literal":rhs["right"]["value"]="32'bx"
    elif bad=="range_bound":rhs["left"]["operands"][1]["right"]=literal(0)
    elif bad=="range_dynamic":rhs["left"]["operands"][1]["left"]=named("gate",2)
    elif bad=="range_kind":rhs["left"]["operands"][1]["selectionKind"]="IndexedUp"
    elif bad=="concat_type":rhs["left"]["type"]="logic[30:0]"
    elif bad=="runtime_tag":rhs["left"]["operands"][1]["constant"]="31'd0"
    elif bad=="target_overlap":rhs["left"]["operands"][1]["value"]=copy.deepcopy(node["left"])
    elif bad=="nested_alias":rhs["right"]["left"]["operands"][0]["value"]=named("a",7,WORD)
    elif bad=="rep_count":rhs["right"]["count"]=literal(31)
    elif bad=="rep_type":rhs["right"]["concat"]["type"]="logic[1:0]"
    with pytest.raises(Unsupported):expand(*args)

def test_capture_identity_and_budgets(monkeypatch):
    from types import SimpleNamespace
    import rtlprep.enum_word_mux_candidates as m
    node,context,types,resolve,raw,declared=sample("rep")
    ast={"node":node};idx={};graph={}
    occ={"ast_path":"/node","instance":"top","context":context,"source":{},
         "historical_status":"captured","flat_assignment_id":0}
    cap={0:(node,"top",False)}
    p=SimpleNamespace(common=lambda *_:({"items":[occ]},{0},{"items":[{"target_selection":{"kind":"whole"}}]},cap,
        SimpleNamespace(resolve_exact=lambda owner,e:resolve(e)),raw,declared,None,
        {"items":[{"target":"top.dst","coverage":"partial","edge_count":0,"constant_target_bits":[]}]},{0:[]}))
    monkeypatch.setattr(m,"Types",lambda _:types)
    assert audit_enum_word_mux(ast,idx,graph,_prepared=p)["counts"]["supported"]==1
    cap[0]=(copy.deepcopy(node),"top",False)
    assert audit_enum_word_mux(ast,idx,graph,_prepared=p)["partial_reasons"]=={"capture_identity_disagreement":1}
    cap[0]=(node,"top",False)
    monkeypatch.setattr(m,"MAX_COORDINATES",1)
    with pytest.raises(ValueError,match="budget"):audit_enum_word_mux(ast,idx,graph,_prepared=p)

@pytest.mark.parametrize("mode",["reverse","absent"])
def test_identity_not_guessed(mode):
    args=sample("rep");e=args[0]["right"]["conditions"][0]["expr"]
    if mode=="reverse":e["left"],e["right"]=e["right"],e["left"]
    else:args[2].types.clear()
    with pytest.raises(Unsupported):expand(*args)
