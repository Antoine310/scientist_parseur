"""Independent exact shape, declaration proof and bounded truth/branch tests."""
import copy
from itertools import product
import pytest
from rtlprep.array_dependencies import Unsupported,layout
from rtlprep.high_composition_candidates import expand,audit_high_composition
from test_selection_composition_pr129 import named,literal,assignment

WORD="logic[31:0]"
TYPES={"load":"logic","op":"logic[1:0]","a":WORD,"sign":"logic","zero":"logic",
       "prev":"logic","inv":"logic","b":WORD,"br":WORD,"en":"logic","cmp":"logic","rp":WORD}

def sample(name):
    typ=WORD if name in ("bm","rr") else "logic"
    raw={"top."+k:v for k,v in (TYPES|{"dst":typ}).items()}
    symbols={k:named(k,i,v) for i,(k,v) in enumerate((TYPES|{"dst":typ}).items(),1)}
    by_symbol={e["symbol"]:"top."+k for k,e in symbols.items()}
    def n(k):return copy.deepcopy(symbols[k])
    def high(k):return {"kind":"Call","type":"integer","subroutine":"$high","arguments":[n(k)],"constant":"31"}
    def bit(k,index):return {"kind":"ElementSelect","type":"logic","value":n(k),"selector":index}
    def binary(op,a,b):return {"kind":"BinaryOp","type":"logic","op":op,"left":a,"right":b}
    def inv(e):return {"kind":"UnaryOp","type":"logic","op":"BitwiseNot","operand":e}
    def mux(test,a,b):return {"kind":"ConditionalOp","type":typ,"conditions":[{"expr":n(test)}],"left":a,"right":b}
    def cat(msb,word):return {"kind":"Concatenation","type":WORD,"operands":[n(msb),
        {"kind":"RangeSelect","type":"logic[31:1]","selectionKind":"Simple","value":n(word),
         "left":high(word),"right":literal(1)}]}
    xor=lambda:binary("BinaryXor",bit("a",high("a")),n("sign"))
    if name=="pm":rhs=binary("BinaryAnd",n("load"),inv(binary("BinaryAnd",bit("op",literal(0)),xor())))
    elif name=="ri":rhs=mux("load",binary("BinaryAnd",
        binary("BinaryAnd",binary("BinaryOr",inv(n("zero")),bit("op",literal(1))),bit("op",literal(0))),xor()),n("prev"))
    elif name=="bm":rhs=mux("load",n("b"),cat("inv","br"))
    else:rhs=mux("load",{"kind":"UnbasedUnsizedIntegerLiteral","type":WORD,"value":"32'd0"},
                 mux("en",cat("cmp","rp"),n("rp")))
    return [assignment(n("dst"),rhs),"continuous",lambda e:by_symbol.get(e.get("symbol")),raw,
            {k:layout(v) for k,v in raw.items()}]

@pytest.mark.parametrize("name",["pm","ri","bm","rr"])
def test_exact_models(name):
    args=sample(name);before=copy.deepcopy(args[0]);c=expand(*args)
    assert args[0]==before and c["high_proofs"][0]["value"]==31
    assert c["high_proofs"][0]["signal"]=="top."+({"pm":"a","ri":"a","bm":"br","rr":"rp"}[name])
    if name in ("pm","ri"):
        def oracle(v):
            if name=="pm":
                l,o,a,s=v
                return int(bool(l and (not o or a==s)))
            l,z,o1,o0,a,s,p=v
            return int(bool((not z or o1) and o0 and a!=s)) if l else p
        assert c["truth_table"]==[{"levels":list(v),"value":oracle(v)} for v in product((0,1),repeat=4 if name=="pm" else 7)]
        assert c["potential_pairs"]==(4 if name=="pm" else 7)
        for i,p in enumerate(c["pairs"]):
            v=p["witness_levels"];other=v.copy();other[i]=1-v[i]
            assert oracle(v)!=oracle(other)
    else:
        assert c["potential_pairs"]==64
        shifted=c["branches"][1]
        assert [p["source_bit"] for p in shifted["pairs"]]==list(range(1,32))+[0]
        assert [p["target_bit"] for p in shifted["pairs"]]==list(range(32))
        assert shifted["pairs"][-1]["source"]=="top."+("inv" if name=="bm" else "cmp")
        if name=="rr":
            assert c["local_values"]==32 and c["branches"][0]["guard_levels"]==[1,None]
            assert c["branches"][2]["guard_levels"]==[0,0]
        else:assert c["local_values"]==0

@pytest.mark.parametrize("bad",["call_name","call_type","call_args","call_identity","call_folded",
    "call_missing_folded","call_arg_constant","raw_width","declared_layout","range_lo","range_kind",
    "range_type","range_constant","base_constant","target_constant","nba","context","timing","compound",
    "word_type","guard_type","guard_pattern","self_target","guard_alias"])
def test_refusals(bad):
    a=sample("bm");node=a[0];rhs=node["right"];cat=rhs["right"];part=cat["operands"][1];call=part["left"]
    if bad=="call_name":call["subroutine"]="$low"
    elif bad=="call_type":call["type"]="logic"
    elif bad=="call_args":call["arguments"].append(copy.deepcopy(call["arguments"][0]))
    elif bad=="call_identity":call["arguments"]=[copy.deepcopy(rhs["left"])]
    elif bad=="call_folded":call["constant"]="30"
    elif bad=="call_missing_folded":del call["constant"]
    elif bad=="call_arg_constant":call["arguments"][0]["constant"]="32'd0"
    elif bad=="raw_width":a[3]["top.br"]="logic[30:0]"
    elif bad=="declared_layout":a[4]["top.br"]=layout("logic[30:0]")
    elif bad=="range_lo":part["right"]=literal(0)
    elif bad=="range_kind":part["selectionKind"]="IndexedDown"
    elif bad=="range_type":part["type"]="logic[30:0]"
    elif bad=="range_constant":part["constant"]="31'd0"
    elif bad=="base_constant":part["value"]["constant"]="32'd0"
    elif bad=="target_constant":node["left"]["constant"]="32'd0"
    elif bad=="nba":node["isNonBlocking"]=True
    elif bad=="context":a[1]="AlwaysComb"
    elif bad=="timing":node["timingControl"]={}
    elif bad=="compound":node["op"]="Add"
    elif bad=="word_type":rhs["type"]="logic[30:0]"
    elif bad=="guard_type":rhs["conditions"][0]["expr"]["type"]="bit"
    elif bad=="guard_pattern":rhs["conditions"][0]["pattern"]={}
    elif bad=="self_target":rhs["left"]=copy.deepcopy(node["left"])
    elif bad=="guard_alias":cat["operands"][0]=copy.deepcopy(rhs["conditions"][0]["expr"])
    with pytest.raises(Unsupported):expand(*a)

@pytest.mark.parametrize("bad",["repeated_coord","wrong_opcode_index","scalar_type","nonzero_default","previous_mismatch","repeated_guard"])
def test_other_refusals(bad):
    a=sample("pm" if bad in ("repeated_coord","wrong_opcode_index","scalar_type") else "rr")
    rhs=a[0]["right"]
    if bad=="repeated_coord":rhs["right"]["operand"]["right"]["right"]=copy.deepcopy(rhs["left"])
    elif bad=="wrong_opcode_index":rhs["right"]["operand"]["left"]["selector"]=literal(2)
    elif bad=="scalar_type":rhs["right"]["operand"]["type"]="bit"
    elif bad=="nonzero_default":rhs["left"]["value"]="32'd1"
    elif bad=="previous_mismatch":
        # Exact identity of previous word must agree with the shifted word.
        rhs["right"]["right"]=copy.deepcopy(rhs["right"]["left"]["operands"][1]["value"])
        rhs["right"]["right"]["symbol"]=next(k for k in [named("b",8,WORD)["symbol"]] if k)
    else:rhs["right"]["conditions"][0]["expr"]=copy.deepcopy(rhs["conditions"][0]["expr"])
    with pytest.raises(Unsupported):expand(*a)

@pytest.mark.parametrize("bad",["capture","edge","row_budget","coordinate_budget","truth_budget"])
def test_audit_boundary(monkeypatch,bad):
    from types import SimpleNamespace
    import rtlprep.high_composition_candidates as m
    node,context,resolve,raw,declared=sample("pm")
    ast={"node":node};idx={};graph={}
    occ={"ast_path":"/node","instance":"top","context":context,"source":{},
         "historical_status":"captured","flat_assignment_id":0}
    cap={0:(node,"top",False)}
    hist={"target":"top.dst","coverage":"partial","edge_count":0,"constant_target_bits":[]}
    p=SimpleNamespace(common=lambda *_:({"items":[occ]},{0},{"items":[{"target_selection":{"kind":"whole"}}]},cap,
        SimpleNamespace(resolve_exact=lambda owner,e:resolve(e)),raw,declared,None,{"items":[hist]},{0:[]}))
    assert audit_high_composition(ast,idx,graph,_prepared=p)["counts"]["supported"]==1
    if bad=="capture":cap[0]=(copy.deepcopy(node),"top",False)
    elif bad=="edge":hist["edge_count"]=1
    else:
        attr={"row_budget":"MAX_ROWS","coordinate_budget":"MAX_COORDINATES","truth_budget":"MAX_TRUTH_ROWS"}[bad]
        monkeypatch.setattr(m,attr,0)
        with pytest.raises(ValueError,match="budget"):audit_high_composition(ast,idx,graph,_prepared=p)
        return
    assert audit_high_composition(ast,idx,graph,_prepared=p)["counts"]["supported"]==0
