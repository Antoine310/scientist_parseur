"""Independent coordinate oracle and narrow refusal boundaries."""
import copy
import pytest
from rtlprep.array_dependencies import Unsupported,layout
from rtlprep.packed_read_mux_candidates import expand,audit_packed_read_mux
from test_selection_composition_pr129 import named,literal,assignment,select

WORD="logic[31:0]"
BANK="logic[31:0][31:0]"
ADDR="logic[5:0]"

def sample():
    raw={"top.dst":WORD,"top.mem":BANK,"top.fp":BANK,"top.addr":ADDR,"top.other":ADDR}
    symbols={"1 dst":"top.dst","2 mem":"top.mem","3 fp":"top.fp","4 addr":"top.addr","5 other":"top.other"}
    def address():return named("addr",4,ADDR)
    def read(name,i):
        lane={"kind":"RangeSelect","type":"logic[4:0]","selectionKind":"Simple",
              "value":address(),"left":literal(4),"right":literal(0)}
        return select(named(name,i,BANK),lane,WORD)
    rhs={"kind":"ConditionalOp","type":WORD,"conditions":[{"expr":select(address(),literal(5))}],
         "left":read("fp",3),"right":read("mem",2)}
    return [assignment(named("dst",1,WORD),rhs),"continuous",lambda e:symbols.get(e.get("symbol")),
            raw,{k:layout(v) for k,v in raw.items()}]

@pytest.mark.parametrize("reverse",[False,True])
def test_exact_choices(reverse):
    a=sample();r=a[0]["right"]
    if reverse:r["left"],r["right"]=r["right"],r["left"]
    before=copy.deepcopy(a[0]);c=expand(*a)
    assert a[0]==before and c["potential_data_pairs"]==2048
    for v,q in enumerate(c["choices"]):
        expected="top.fp" if bool(v//32)!=reverse else "top.mem"
        assert q=={"address_value":v,"guard_level":v//32,"source":expected,"source_packed_indices":[v%32]}
    assert c["inner_mapping"]==[{"source_bit":i,"target_bit":i} for i in range(32)]
    assert c["bank_values"]=="not_inferred" and c["address_reachability"]=="not_proven"
    assert [x["bit"] for x in c["control_coordinates"]]==list(range(6))

@pytest.mark.parametrize("bad",["context","nba","timing","compound","target_type","target_tag",
    "condition_pattern","guard_bit","guard_dynamic","guard_type","guard_tag","addr_width","guard_alias",
    "read_type","read_tag","bank_type","bank_tag","bank_alias","bank_missing","raw_bank","declared_bank",
    "lane_kind","lane_type","lane_tag","lane_high","lane_low","lane_dynamic","selector_alias",
    "selector_symbol","selector_type","selector_tag"])
def test_refusals(bad):
    a=sample();node=a[0];r=node["right"];g=r["conditions"][0]["expr"];left=r["left"];sel=left["selector"]
    if bad=="context":a[1]="AlwaysFF"
    elif bad=="nba":node["isNonBlocking"]=True
    elif bad=="timing":node["timingControl"]={}
    elif bad=="compound":node["op"]="Add"
    elif bad=="target_type":node["left"]["type"]="logic[30:0]"
    elif bad=="target_tag":node["left"]["constant"]="32'd0"
    elif bad=="condition_pattern":r["conditions"][0]["pattern"]={}
    elif bad=="guard_bit":g["selector"]=literal(4)
    elif bad=="guard_dynamic":g["selector"]=named("addr",4,ADDR)
    elif bad=="guard_type":g["type"]="bit"
    elif bad=="guard_tag":g["constant"]="1'b1"
    elif bad=="addr_width":g["value"]["type"]="logic[4:0]"
    elif bad=="guard_alias":g["value"]=named("other",5,ADDR)
    elif bad=="read_type":left["type"]="logic[30:0]"
    elif bad=="read_tag":left["constant"]="32'd0"
    elif bad=="bank_type":left["value"]["type"]="logic[30:0][31:0]"
    elif bad=="bank_tag":left["value"]["constant"]="1024'd0"
    elif bad=="bank_alias":left["value"]=copy.deepcopy(r["right"]["value"])
    elif bad=="bank_missing":left["value"]["symbol"]="99 fp"
    elif bad=="raw_bank":a[3]["top.fp"]="logic[31:0][30:0]"
    elif bad=="declared_bank":a[4]["top.fp"]=layout("logic[31:0][30:0]")
    elif bad=="lane_kind":sel["selectionKind"]="IndexedDown"
    elif bad=="lane_type":sel["type"]="logic[5:0]"
    elif bad=="lane_tag":sel["constant"]="5'd0"
    elif bad=="lane_high":sel["left"]=literal(5)
    elif bad=="lane_low":sel["right"]=literal(1)
    elif bad=="lane_dynamic":sel["left"]=named("addr",4,ADDR)
    elif bad=="selector_alias":sel["value"]=named("other",5,ADDR)
    elif bad=="selector_symbol":sel["value"]["symbol"]="99 addr"
    elif bad=="selector_type":sel["value"]["type"]="logic[6:0]"
    elif bad=="selector_tag":sel["value"]["constant"]="6'd0"
    with pytest.raises(Unsupported):expand(*a)

@pytest.mark.parametrize("bad",["capture","edge","row_budget","choice_budget","pair_budget"])
def test_audit_boundary(monkeypatch,bad):
    from types import SimpleNamespace
    import rtlprep.packed_read_mux_candidates as m
    node,context,resolve,raw,declared=sample()
    ast={"node":node};idx={};graph={}
    occ={"ast_path":"/node","instance":"top","context":context,"source":{},
         "historical_status":"captured","flat_assignment_id":0}
    cap={0:(node,"top",False)}
    hist={"target":"top.dst","coverage":"partial","edge_count":0,"constant_target_bits":[]}
    p=SimpleNamespace(common=lambda *_:({"items":[occ]},{0},{"items":[{"target_selection":{"kind":"whole"}}]},cap,
        SimpleNamespace(resolve_exact=lambda owner,e:resolve(e)),raw,declared,None,{"items":[hist]},{0:[]}))
    assert audit_packed_read_mux(ast,idx,graph,_prepared=p)["counts"]["supported"]==1
    if bad=="capture":cap[0]=(copy.deepcopy(node),"top",False)
    elif bad=="edge":hist["edge_count"]=1
    else:
        attr={"row_budget":"MAX_ROWS","choice_budget":"MAX_CHOICES","pair_budget":"MAX_PAIRS"}[bad]
        monkeypatch.setattr(m,attr,0)
        with pytest.raises(ValueError,match="budget"):audit_packed_read_mux(ast,idx,graph,_prepared=p)
        return
    assert audit_packed_read_mux(ast,idx,graph,_prepared=p)["counts"]["supported"]==0
