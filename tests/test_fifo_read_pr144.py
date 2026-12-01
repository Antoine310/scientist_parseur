"""Exact converted parent localparam and two packed lanes; fail closed."""
import copy
from types import SimpleNamespace
import pytest
from rtlprep.array_dependencies import Unsupported,layout
from rtlprep.fifo_read_candidates import expand,audit_fifo_read,depth_receipt,WORD,BANK,SELECTOR,UNSIGNED,SIGNED,FAMILY
from test_selection_composition_pr129 import named,literal,assignment,select

def converted(typ,operand):
    return {"kind":"Conversion","type":typ,"operand":operand}

def sample():
    p={"kind":"Parameter","name":"DEPTH","addr":51,"type":UNSIGNED,"value":"32'd2",
       "isPort":True,"isLocal":False,"isBody":False,
       "initializer":{**converted(UNSIGNED,{**named("FIFO_DEPTH",61,SIGNED),"constant":"2"}),"constant":"32'd2"}}
    q={"kind":"Parameter","name":"FIFO_DEPTH","addr":61,"type":SIGNED,"value":"2",
       "isPort":False,"isLocal":True,"isBody":True,
       "initializer":{**converted(SIGNED,{**literal(2),"constant":"2"}),"constant":"2"}}
    inv=({"parent":None,"parent.child":"parent"},{"51":("parent.child",p),"61":("parent",q)})
    owner="parent.child"
    raw={owner+".dst":WORD,owner+".bypass":WORD,owner+".bank":BANK,owner+".sel":SELECTOR}
    names=list(raw);symbols={f"{i+1} {k.rsplit('.',1)[1]}":k for i,k in enumerate(names)}
    def nv(n):
        k=owner+"."+n
        return named(n,names.index(k)+1,raw[k])
    def resolve(o,e):return symbols.get(e.get("symbol")) if o==owner else None
    depth={**named("DEPTH",51,UNSIGNED),"constant":"32'd2"}
    cond={"kind":"BinaryOp","op":"Equality","type":"bit","left":depth,
          "right":{**converted(UNSIGNED,{**literal(0),"constant":"0"}),"constant":"32'd0"},
          "constant":"1'b0"}
    rhs={"kind":"ConditionalOp","type":WORD,"conditions":[{"expr":cond}],
         "left":nv("bypass"),"right":select(nv("bank"),nv("sel"),WORD)}
    node=assignment(nv("dst"),rhs)
    return [node,"AlwaysComb",owner,resolve,raw,{n:layout(t) for n,t in raw.items()},inv]

def test_contract():
    a=sample();before=copy.deepcopy(a[0]);c=expand(*a)
    assert a[0]==before and c["family"]==FAMILY
    assert (c["potential_pairs"],c["local_value_records"],c["truth_rows"],len(c["control_coordinates"]))==(64,0,2,1)
    assert c["configuration"]=={"value":2,"width":32,"conversion":"nonnegative_signed_to_unsigned_same_width",
        "chain":[{"instance":"parent.child","parameter":"DEPTH","type":UNSIGNED,
                  "method":"immediate_parent_reference_through_conversion"},
                 {"instance":"parent","parameter":"FIFO_DEPTH","type":SIGNED,
                  "method":"direct_typed_literal_localparam"}]}
    assert c["selected_branch"]=="packed_memory_read" and c["comparison_result"]==0
    assert c["inactive_bypass"]["endpoint"]["signal"]=="parent.child.bypass" and c["inactive_bypass"]["active_pairs"]==0
    assert c["control_coordinates"]==[{"signal":"parent.child.sel","bit":0}]
    for i,choice in enumerate(c["choices"]):
        assert choice=={"selector_value":i,"source_packed_indices":[i],
                        "pairs":[{"source":"parent.child.bank","source_packed_indices":[i],"source_bit":j,
                                  "target":"parent.child.dst","target_bit":j,"role":"positional"} for j in range(32)]}
    assert len(c["choices"])==2 and c["out_of_range_binary_selector"] is False
    assert c["fifo_state_or_occupancy"]=="not_proven" and c["permanent_constant"]=="not_inferred"

@pytest.mark.parametrize("bad",["context","blocking","compound","timing","result_type","target_tag","mux_tag",
    "missing_condition","condition_pattern","condition_type","condition_op","condition_tag"])
def test_assignment_refusals(bad):
    a=sample();n=a[0];r=n["right"];c=r["conditions"][0]["expr"]
    if bad=="context":a[1]="continuous"
    elif bad=="blocking":n["isNonBlocking"]=True
    elif bad=="compound":n["op"]="Add"
    elif bad=="timing":n["timingControl"]={}
    elif bad=="result_type":n["type"]="logic[30:0]"
    elif bad=="target_tag":n["left"]["constant"]="32'd0"
    elif bad=="mux_tag":r["constant"]="32'd0"
    elif bad=="missing_condition":r["conditions"]=[]
    elif bad=="condition_pattern":r["conditions"][0]["pattern"]={}
    elif bad=="condition_type":c["type"]="logic"
    elif bad=="condition_op":c["op"]="Inequality"
    elif bad=="condition_tag":c["constant"]="1'b1"
    with pytest.raises(Unsupported):expand(*a)

@pytest.mark.parametrize("bad",["missing_parent","child_symbol","child_owner","child_address","child_name","child_role",
    "child_type","child_value","child_tag","child_init_kind","child_init_type","child_init_tag",
    "parent_symbol","parent_owner","parent_address","parent_role","parent_type","parent_value","parent_ref_tag",
    "parent_init_kind","parent_init_type","parent_literal_value","parent_literal_type","parent_literal_tag",
    "parent_init_tag","negative","zero_literal","zero_tag","runtime_parent","ambiguous_parent"])
def test_parameter_refusals(bad):
    a=sample();c=a[0]["right"]["conditions"][0]["expr"];ref=c["left"]
    parents,params=a[6];p=params["51"][1];q=params["61"][1];init=p["initializer"];parent_ref=init["operand"]
    qi=q["initializer"];leaf=qi["operand"]
    if bad=="missing_parent":parents["parent.child"]=None
    elif bad=="child_symbol":ref["symbol"]="999 DEPTH"
    elif bad=="child_owner":params["51"]=("parent",p)
    elif bad=="child_address":p["addr"]=99
    elif bad=="child_name":p["name"]="other"
    elif bad=="child_role":p["isLocal"]=True
    elif bad=="child_type":p["type"]="int"
    elif bad=="child_value":p["value"]="32'd1"
    elif bad=="child_tag":ref["constant"]="32'd1"
    elif bad=="child_init_kind":init["kind"]="NamedValue"
    elif bad=="child_init_type":init["type"]=SIGNED
    elif bad=="child_init_tag":init["constant"]="32'd1"
    elif bad=="parent_symbol":parent_ref["symbol"]="999 FIFO_DEPTH"
    elif bad=="parent_owner":params["61"]=("other",q)
    elif bad=="parent_address":q["addr"]=99
    elif bad=="parent_role":q.update(isPort=True,isLocal=False,isBody=False)
    elif bad=="parent_type":q["type"]="int"
    elif bad=="parent_value":q["value"]="3"
    elif bad=="parent_ref_tag":parent_ref["constant"]="3"
    elif bad=="parent_init_kind":qi["kind"]="NamedValue"
    elif bad=="parent_init_type":qi["type"]=UNSIGNED
    elif bad=="parent_literal_value":leaf["value"]="3"
    elif bad=="parent_literal_type":leaf["type"]="int unsigned"
    elif bad=="parent_literal_tag":leaf["constant"]="3"
    elif bad=="parent_init_tag":qi["constant"]="3"
    elif bad=="negative":leaf.update(value="-2",constant="-2");qi["constant"]="-2";q["value"]="-2"
    elif bad=="zero_literal":c["right"]["operand"]["value"]="1"
    elif bad=="zero_tag":c["right"]["constant"]="32'd1"
    elif bad=="runtime_parent":
        resolve=a[3];a[3]=lambda o,e:"parent.FIFO_DEPTH" if o=="parent" else resolve(o,e)
    elif bad=="ambiguous_parent":params.pop("61")
    with pytest.raises(Unsupported):expand(*a)

@pytest.mark.parametrize("bad",["bypass_type","bypass_tag","bypass_missing","select_tag","select_type",
    "bank_type","bank_tag","bank_layout","selector_type","selector_tag","selector_layout","selector_missing",
    "overlap_target_bypass","overlap_selector_bank"])
def test_endpoint_refusals(bad):
    a=sample();n=a[0];r=n["right"];alt=r["right"];bank=alt["value"];sel=alt["selector"];o=a[2]
    if bad=="bypass_type":r["left"]["type"]="logic[30:0]"
    elif bad=="bypass_tag":r["left"]["constant"]="32'd0"
    elif bad=="bypass_missing":r["left"]["symbol"]="99 bypass"
    elif bad=="select_tag":alt["constant"]="32'd0"
    elif bad=="select_type":alt["type"]="logic[30:0]"
    elif bad=="bank_type":a[4][o+".bank"]="logic[0:1][31:0]"
    elif bad=="bank_tag":bank["constant"]="64'd0"
    elif bad=="bank_layout":a[5][o+".bank"]=layout("logic[0:1][31:0]")
    elif bad=="selector_type":sel["type"]="logic"
    elif bad=="selector_tag":sel["constant"]="1'b0"
    elif bad=="selector_layout":a[5][o+".sel"]=layout("logic[1:0]")
    elif bad=="selector_missing":sel["symbol"]="99 sel"
    elif bad=="overlap_target_bypass":r["left"]=copy.deepcopy(n["left"])
    elif bad=="overlap_selector_bank":
        resolve=a[3];a[3]=lambda o,e: o+".bank" if e is sel else resolve(o,e)
    with pytest.raises(Unsupported):expand(*a)

@pytest.mark.parametrize("bad",["capture","missing_capture","partial","residual","edge","constant","target","selection",
    "access_reason","flat_reason","guard","event","row_budget","coordinate_budget","process_control"])
def test_audit_boundary(monkeypatch,bad):
    import rtlprep.fifo_read_candidates as m
    n,context,owner,resolver,raw,declared,inv=sample()
    ast={"node":n};cap={0:(n,owner,False)};residual={0}
    occ={"ast_path":"/node","instance":owner,"context":context,"source":{},"historical_status":"captured","flat_assignment_id":0}
    h={"target":owner+".dst","coverage":"partial","edge_count":0,"constant_target_bits":[],"reason":"partial_bit_access"}
    access={"target":owner+".dst","target_selection":{"kind":"whole"},"reason":"unsupported_rhs_ConditionalOp"}
    edges={0:[]};path={"process_ast_path":"/proc","controls":[],"interpretation":"syntax_only"}
    p=SimpleNamespace(common=lambda *_:({"items":[occ]},residual,{"items":[access]},cap,
        SimpleNamespace(resolve_exact=resolver),raw,declared,inv,{"items":[h]},edges))
    monkeypatch.setattr(m,"ancestors",lambda *_:[("/inst",{"kind":"Instance"}),("/node",n)])
    monkeypatch.setattr(m,"control_path",lambda *a,**k:path)
    assert audit_fifo_read(ast,{}, {},_prepared=p)["counts"]["supported"]==1
    if bad=="capture":cap[0]=(copy.deepcopy(n),owner,False)
    elif bad=="missing_capture":cap.clear()
    elif bad=="partial":cap[0]=(n,owner,True)
    elif bad=="residual":residual.clear()
    elif bad=="edge":edges[0].append({"assignment_id":0})
    elif bad=="constant":h["constant_target_bits"]=[0]
    elif bad=="target":access["target"]="other"
    elif bad=="selection":access["target_selection"]={"kind":"bit","index":0}
    elif bad=="access_reason":access["reason"]="other"
    elif bad=="flat_reason":h["reason"]="other"
    elif bad=="guard":access["guards"]=[{}]
    elif bad=="event":h["events"]=[{}]
    elif bad=="process_control":path["controls"]=[{"kind":"Conditional"}]
    else:
        monkeypatch.setattr(m,{"row_budget":"MAX_ROWS","coordinate_budget":"MAX_RECORDS"}[bad],0)
        with pytest.raises(ValueError,match="budget"):audit_fifo_read(ast,{}, {},_prepared=p)
        return
    assert audit_fifo_read(ast,{}, {},_prepared=p)["counts"]["supported"]==0
