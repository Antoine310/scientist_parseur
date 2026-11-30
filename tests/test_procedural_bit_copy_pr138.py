"""Narrow statement-local scope and explicit unsupported-context receipts."""
import copy
import pytest
from rtlprep.array_dependencies import Unsupported,layout
from rtlprep.procedural_bit_copy_candidates import expand,control_path,audit_procedural_bit_copy
from test_selection_composition_pr129 import named,literal,assignment,select

def sample():
    raw={"top.dst":"logic","top.word":"logic[31:0]"}
    symbols={"1 dst":"top.dst","2 word":"top.word"}
    node=assignment(named("dst",1),select(named("word",2,"logic[31:0]"),literal(14)))
    return [node,"AlwaysComb",lambda e:symbols.get(e.get("symbol")),raw,{k:layout(v) for k,v in raw.items()}]

def tree(node):
    case={"kind":"Case","condition":"Inside","expr":named("mode",3,"logic[1:0]"),
          "items":[{"expressions":[literal(0)],"stmt":{"kind":"ExpressionStatement","expr":node}}]}
    return {"p":{"kind":"ProceduralBlock","procedureKind":"AlwaysComb",
        "body":{"kind":"Conditional","conditions":[{"expr":named("en",4)}],"ifTrue":case}}}

PATH="/p/body/ifTrue/items/0/stmt/expr"

@pytest.mark.parametrize("bit",[0,14,31])
def test_local_copy(bit):
    a=sample();a[0]["right"]["selector"]=literal(bit);before=copy.deepcopy(a[0]);c=expand(*a)
    assert a[0]==before and c["pairs"]==[{"source":"top.word","source_bit":bit,
        "target":"top.dst","target_bit":0,"role":"statement_local_copy"}]
    assert c["truth_table"]==[{"source_value":0,"assigned_value":0},{"source_value":1,"assigned_value":1}]
    assert c["priority"]==c["writer_completeness"]=="not_proven"

@pytest.mark.parametrize("bad",["continuous","ff","nba","timing","compound","result_type","dst_type","dst_tag",
    "source_type","source_tag","read_tag","selector_type","selector_tag","selector_dynamic",
    "negative","out_of_range","missing_source","raw_type","declared_type"])
def test_expression_refusals(bad):
    a=sample();n=a[0];r=n["right"];s=r["selector"]
    if bad=="continuous":a[1]="continuous"
    elif bad=="ff":a[1]="AlwaysFF"
    elif bad=="nba":n["isNonBlocking"]=True
    elif bad=="timing":n["timingControl"]={}
    elif bad=="compound":n["op"]="Add"
    elif bad=="result_type":n["type"]="bit"
    elif bad=="dst_type":n["left"]["type"]="bit"
    elif bad=="dst_tag":n["left"]["constant"]="1'b0"
    elif bad=="source_type":r["value"]["type"]="logic[30:0]"
    elif bad=="source_tag":r["value"]["constant"]="32'd0"
    elif bad=="read_tag":r["constant"]="1'b0"
    elif bad=="selector_type":s["type"]="integer"
    elif bad=="selector_tag":s["constant"]="15"
    elif bad=="selector_dynamic":r["selector"]=named("dst",1)
    elif bad=="negative":s["value"]="-1"
    elif bad=="out_of_range":s["value"]="32"
    elif bad=="missing_source":r["value"]["symbol"]="99 word"
    elif bad=="raw_type":a[3]["top.word"]="logic[30:0]"
    elif bad=="declared_type":a[4]["top.word"]=layout("logic[30:0]")
    with pytest.raises(Unsupported):expand(*a)

def test_control_path():
    a=tree(sample()[0]);c=control_path(a,PATH)
    assert c=={"process_ast_path":"/p","interpretation":"syntax_only","controls":[
        {"ast_path":"/p/body","kind":"Conditional","branch":"ifTrue","condition_ast_path":"/p/body/conditions/0/expr"},
        {"ast_path":"/p/body/ifTrue","kind":"Case","mode":"Inside","item_index":0,
         "selector_ast_path":"/p/body/ifTrue/expr","labels_ast_path":"/p/body/ifTrue/items/0/expressions"}]}

@pytest.mark.parametrize("bad",["process","mode","normal","if_pattern","empty_labels","opaque","budget"])
def test_path_refusals(monkeypatch,bad):
    import rtlprep.procedural_bit_copy_candidates as m
    a=tree(sample()[0]);p=a["p"];cond=p["body"];case=cond["ifTrue"]
    if bad=="process":p["procedureKind"]="AlwaysFF"
    elif bad=="mode":case["condition"]="Wildcard"
    elif bad=="normal":case["condition"]="Normal"
    elif bad=="if_pattern":cond["conditions"][0]["pattern"]={}
    elif bad=="empty_labels":case["items"][0]["expressions"]=[]
    elif bad=="opaque":cond["kind"]="Timed"
    elif bad=="budget":monkeypatch.setattr(m,"MAX_PATH_DEPTH",1)
    with pytest.raises(Unsupported):control_path(a,PATH)

@pytest.mark.parametrize("bad",["capture","edge","residual","context","row_budget","writer_budget"])
def test_audit_boundary(monkeypatch,bad):
    from types import SimpleNamespace
    import rtlprep.procedural_bit_copy_candidates as m
    node,context,resolve,raw,declared=sample()
    ast=tree(node);idx={};graph={}
    occ={"ast_path":PATH,"instance":"top","context":context,"source":{},
         "historical_status":"captured","flat_assignment_id":0}
    cap={0:(node,"top",True)};residual={0}
    hist={"target":"top.dst","coverage":"partial","edge_count":0,"constant_target_bits":[]}
    access={"target_selection":{"kind":"whole"},"reason":"unsupported_procedural_context","guards":[]}
    p=SimpleNamespace(common=lambda *_:({"items":[occ]},residual,{"items":[access]},cap,
        SimpleNamespace(resolve_exact=lambda owner,e:resolve(e)),raw,declared,None,{"items":[hist]},{0:[]}))
    assert audit_procedural_bit_copy(ast,idx,graph,_prepared=p)["counts"]["supported"]==1
    if bad=="capture":cap[0]=(copy.deepcopy(node),"top",True)
    elif bad=="edge":hist["edge_count"]=1
    elif bad=="residual":residual.clear()
    elif bad=="context":cap[0]=(node,"top",False)
    else:
        monkeypatch.setattr(m,{"row_budget":"MAX_ROWS","writer_budget":"MAX_OBSERVED_WRITERS"}[bad],0)
        with pytest.raises(ValueError,match="budget"):audit_procedural_bit_copy(ast,idx,graph,_prepared=p)
        return
    assert audit_procedural_bit_copy(ast,idx,graph,_prepared=p)["counts"]["supported"]==0
