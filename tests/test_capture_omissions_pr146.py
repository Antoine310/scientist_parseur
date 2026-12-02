from copy import deepcopy
import pytest
from rtlprep.capture_omissions import reconcile,syntax,at

def sample(expr, selections, cls="selection_gate_missed_syntax", lhs=None):
    lhs=lhs or {"kind":"NamedValue","type":"logic"}
    node={"kind":"Assignment","left":lhs,"right":expr,"source_file":"fixture.sv","source_line":1}
    row={"ast_path":"/assign","instance":"fixture","context":"AlwaysComb","source":{"file":"fixture.sv","line":1},
         "lhs_kind":lhs["kind"],"rhs_kind":expr["kind"],"classification":cls,"flat_assignment_id":None,
         "historical_status":"unsupported_target" if cls=="unsupported_target" else "selection_gate_negative",
         "selections":selections,"call_argument_selection":any(x["inside_call_arguments"] for x in selections)}
    return {"assign":node},{"historical_replay_exact":True,"complete_within_scope":True,"items":[row],
                            "counts":{"classification":{cls:1}}}

SEL={"kind":"ElementSelect","type":"logic"}
@pytest.mark.parametrize("expr,path,family,call",[
    ({"kind":"Call","arguments":[SEL]},"/right/arguments/0","call_argument",True),
    ({"kind":"ConditionalOp","conditions":[{"expr":SEL}]},"/right/conditions/0/expr","conditional_condition",False),
    ({"kind":"StructuredAssignmentPattern","memberSetters":[{"expr":SEL}]},"/right/memberSetters/0/expr","structured_member_setter",False),
])
def test_syntax_roles(expr,path,family,call):
    a,c=sample(expr,[{"kind":"ElementSelect","path":path,"inside_call_arguments":call}])
    before=deepcopy((a,c)); r=reconcile(a,c)
    assert r["items"][0]["family"]==family and r["items"][0]["status"]=="syntax_witness_only"
    assert r["items"][0]["selection_receipts"][0]["roles"]==[family]
    assert (a,c)==before and r["new_historical_edges"]==0

@pytest.mark.parametrize("kind,family",[("MemberAccess","member_target"),("NamedValue","named_target")])
def test_target_refusal(kind,family):
    a,c=sample(SEL,[{"kind":"ElementSelect","path":"/right","inside_call_arguments":False}],
               "unsupported_target",{"kind":kind,"type":"logic"})
    row=reconcile(a,c)["items"][0]
    assert row["family"]==family and row["status"]=="target_still_refused"
    assert row["historical_flat_assignment_id"] is None

@pytest.mark.parametrize("field,value",[
    ("flat_assignment_id",0),("historical_status","captured"),("ast_path","/missing"),
    ("lhs_kind","MemberAccess"),("source",{"file":"other","line":1}),
    ("selections",[]),("call_argument_selection",False),
])
def test_reject_inconsistent_receipt(field,value):
    a,c=sample({"kind":"Call","arguments":[SEL]},[{"kind":"ElementSelect","path":"/right/arguments/0","inside_call_arguments":True}])
    c["items"][0][field]=value
    with pytest.raises(ValueError):reconcile(a,c)

def test_reject_duplicate():
    a,c=sample(SEL,[{"kind":"ElementSelect","path":"/right","inside_call_arguments":False}])
    c["items"]*=2
    with pytest.raises(ValueError):reconcile(a,c)

def test_reject_unverified_census():
    a,c=sample(SEL,[{"kind":"ElementSelect","path":"/right","inside_call_arguments":False}])
    c["historical_replay_exact"]=False
    with pytest.raises(ValueError):reconcile(a,c)

def test_budget():
    node={"right":SEL}
    with pytest.raises(ValueError,match="budget"):syntax(node,[100000])

def test_depth():
    node=SEL
    for _ in range(130):node={"operand":node}
    with pytest.raises(ValueError,match="budget"):syntax({"right":node},[0])

def test_pointer_escape():
    assert at({"a/b":{"~x":[5]}},"/a~1b/~0x/0")==5
