"""Reconciliation boundary tests, not proofs of individual producer models."""
import copy
import pytest
from rtlprep import consolidated_alu_candidates as m

def sample():
    src={"file":"alu.sv","line":1};target="cv32e40p_alu.a";owner="cv32e40p_alu"
    h={"assignment_id":0,"instance":owner,"target":target,"source_location":src,
       "assignment_kind":"continuous","procedure_kind":None,"lhs_type":"logic[3:0]"}
    residual={"exact_replay":True,"residual_ids":[0],"rows":[h]}
    site={"ast_path":"/a","instance":owner,"context":"continuous","historical_status":"captured","flat_assignment_id":0}
    census={"historical_replay_exact":True,"complete_within_scope":True,"items":[site],"counts":{}}
    index={"top":owner,"source_fingerprint":"fp","signals":[{"instance_path":owner,"name":"a","type":"logic[3:0]"}]}
    graph={"top":owner,"source_fingerprint":"fp","bit_dependency_graph":{"items":[
        {"assignment_id":0,"coverage":"partial","edge_count":0,"constant_target_bits":[],"target":target}]},
        "bit_accesses":{"items":[{"target":target,"target_selection":{"kind":"whole"}}]}}
    row={"flat_assignment_id":0,"instance":owner,"target":target,"source_location":src,
         "assignment_kind":"continuous","procedure_kind":None,"coverage":"candidate",
         "candidate":{"target":{"signal":target,"declared_type":"logic[3:0]","expression_type":"logic[3:0]",
                                "outer_packed_indices":[],"bits_lsb_first":[0,1,2,3]}}}
    report={"schema_version":1,"scope":"test","design_coverage":"not_measured","functional_influence":"not_proven",
            "counts":{"truncated":False,"roots":1,"supported":1,"partial":0},"items":[row]}
    empty=copy.deepcopy(report);empty["items"]=[];empty["counts"].update(roots=0,supported=0)
    refused=copy.deepcopy(report);del refused["items"][0]["candidate"];refused["items"][0].update(coverage="partial",reason="outside_scope")
    refused["counts"].update(supported=0,partial=1)
    return [residual,census,index,graph,{"pr97":report,"pr96":refused,"pr98":empty}]

def test_matrix_and_receipts():
    a=sample();before=copy.deepcopy(a);r=m.reconcile(*a);row=r["rows"][0]
    assert row["status"]=="single_candidate" and row["candidate_producers"]==["pr97"]
    assert r["counts"]["cell_states"]=={"candidate":1,"refused":1,"not_observed_in_producer":1}
    assert row["producer_states"]["pr97"]["row_sha256"]==m.digest(a[4]["pr97"]["items"][0])
    assert r["producer_reports"]["pr97"]["report_sha256"]==m.digest(a[4]["pr97"])
    assert row["producer_states"]["pr96"]["reason"]=="outside_scope"
    assert row["producer_states"]["pr98"]=={"status":"not_observed_in_producer"}
    row["historical"]["target"]="changed";assert a==before

@pytest.mark.parametrize("kind,expected",[("none","uncharacterized"),("multiple","unresolved_multiple_candidates")])
def test_unresolved(kind,expected):
    a=sample();a[4]["pr98"]=copy.deepcopy(a[4]["pr97"])
    if kind=="none":a[4]["pr97"]=a[4]["pr96"];a[4]["pr98"]=a[4]["pr96"]
    r=m.reconcile(*a);assert r["rows"][0]["status"]==expected
    assert r["scope_exclusions"]["multiple_producer_semantic_comparison"]=="not_performed"

@pytest.mark.parametrize("typ,sel,want",[
    ("logic",{"kind":"whole"},([],[0])),
    ("logic[3:0]",{"kind":"bit","index":2},([],[2])),
    ("logic[7:0][2:0]",{"kind":"bit","index":5},([5],[0,1,2])),
    ("logic[31:0]",{"kind":"range","msb":15,"lsb":8},([],list(range(8,16))))])
def test_coordinates(typ,sel,want):assert m.target_coordinates(typ,sel)==want

@pytest.mark.parametrize("typ,sel",[
    ("bit",{"kind":"whole"}),("logic[2:0][1:0]",{"kind":"whole"}),
    ("logic[3:0]",{"kind":"bit","index":True}),("logic[3:0]",{"kind":"bit","index":4}),
    ("logic[3:0]",{"kind":"range","msb":0,"lsb":2}),("logic[3:0]",{"kind":"dynamic"}),
    ("logic[64:0]",{"kind":"whole"})])
def test_bad_coordinates(typ,sel):
    with pytest.raises(ValueError):m.target_coordinates(typ,sel)

@pytest.mark.parametrize("bad",["duplicate","missing_history","duplicate_capture","fingerprint","owner","source",
    "wrong_target","wrong_bits","bool_bit","coverage","truncated","counts","reason","wrong_id","edge","constant",
    "promoted","context","declared_type","expression_type","report_budget","row_budget","byte_budget"])
def test_fail_closed(bad,monkeypatch):
    a=sample();h,c,i,g,rs=a;p=rs["pr97"];row=p["items"][0];t=row["candidate"]["target"]
    if bad=="duplicate":p["items"].append(copy.deepcopy(row));p["counts"].update(roots=2,supported=2)
    elif bad=="missing_history":h["rows"]=[]
    elif bad=="duplicate_capture":c["items"].append(copy.deepcopy(c["items"][0]))
    elif bad=="fingerprint":g["source_fingerprint"]="other"
    elif bad=="owner":row["instance"]="other"
    elif bad=="source":row["source_location"]={"file":"other","line":1}
    elif bad=="wrong_target":t["signal"]="other"
    elif bad=="wrong_bits":t["bits_lsb_first"]=[0,1,3,2]
    elif bad=="bool_bit":t["bits_lsb_first"]=[False,1,2,3]
    elif bad=="coverage":row["coverage"]="partial"
    elif bad=="truncated":p["counts"]["truncated"]=True
    elif bad=="counts":p["counts"]["supported"]=0
    elif bad=="reason":rs["pr96"]["items"][0].pop("reason")
    elif bad=="wrong_id":row["flat_assignment_id"]=True
    elif bad=="edge":g["bit_dependency_graph"]["items"][0]["edge_count"]=1
    elif bad=="constant":g["bit_dependency_graph"]["items"][0]["constant_target_bits"]=[0]
    elif bad=="promoted":p["historical_graph_promoted"]=True
    elif bad=="context":row["procedure_kind"]="AlwaysFF"
    elif bad=="declared_type":t["declared_type"]="logic[4:0]"
    elif bad=="expression_type":t["expression_type"]="logic"
    elif bad=="report_budget":monkeypatch.setattr(m,"MAX_REPORTS",1)
    elif bad=="row_budget":monkeypatch.setattr(m,"MAX_ROWS",1)
    elif bad=="byte_budget":monkeypatch.setattr(m,"MAX_BYTES",1)
    with pytest.raises(ValueError):m.reconcile(*a)

def test_overlap_not_conflict():
    a=sample();h,c,i,g,rs=a
    h["residual_ids"].append(1);h["rows"].append({**h["rows"][0],"assignment_id":1})
    c["items"].append({**c["items"][0],"ast_path":"/b","flat_assignment_id":1})
    g["bit_dependency_graph"]["items"].append({**g["bit_dependency_graph"]["items"][0],"assignment_id":1})
    g["bit_accesses"]["items"].append(copy.deepcopy(g["bit_accesses"]["items"][0]))
    rs["pr97"]["items"].append({**rs["pr97"]["items"][0],"flat_assignment_id":1})
    rs["pr97"]["counts"].update(roots=2,supported=2)
    r=m.reconcile(*a)
    assert r["counts"]["overlapping_destination_coordinates"]==4
    assert all(x["assignment_ids"]==[0,1] and x["status"]=="multiple_residual_occurrences_not_writer_conflict"
               for x in r["destination_overlaps"])

def test_mutation_gate(monkeypatch):
    h,c,i,g,rs=sample()
    monkeypatch.setattr(m,"audit_residuals",lambda *_:h)
    monkeypatch.setattr(m,"audit_capture",lambda *_:c)
    def mutate(ast,*_):ast["changed"]=True;return rs["pr97"]
    with pytest.raises(ValueError,match="reference_mutated_by_pr97"):
        m.audit_consolidated({},i,g,{"pr97":mutate})

def test_packed_target_adapter():
    h={"target":"top.word","lhs_type":"logic[1:0]"}
    c={"target":"top.word","outer_index":2,
       "pairs":[{"target":"top.word","target_packed_indices":[2],"target_bit":1}],
       "local_values":[{"target":"top.word","target_packed_indices":[2],"target_bit":0}]}
    m.candidate_target("pr121",c,h,"logic[3:0][1:0]",[2],[0,1])
    c["local_values"][0]["target_bit"]=1
    with pytest.raises(ValueError,match="partition"):m.candidate_target("pr121",c,h,"logic[3:0][1:0]",[2],[0,1])
