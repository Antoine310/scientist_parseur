"""PR145: structural consolidation boundaries, never producer semantic proof."""
import copy
import json
import pytest
from rtlprep import consolidated_core_candidates as m
from rtlprep.typed_layout import Types
from test_consolidated_alu_pr136 import sample as alu_sample
from scripts.run_consolidated_core_pr145 import compare_sibling

def sample():
    h,c,i,g,rs=json.loads(json.dumps(alu_sample()).replace("cv32e40p_alu",m.TOP))
    h["recovered_ids"]=[]
    h["rows"][0]["rhs_type"]="logic[3:0]"
    site=c["items"][0]
    site.update(source=h["rows"][0]["source_location"],classification="captured",call_argument_selection=False)
    c["counts"]={"classification":{"captured":1},"ast_occurrences":1}
    g["bit_dependency_graph"]["edges"]=[]
    ast={"design":{"members":[]},"a":{"kind":"Assignment","left":{"type":"logic[3:0]"},"right":{"type":"logic[3:0]"}}}
    return [ast,h,c,i,g,rs]

def exact_row(site,candidate,residual=True):
    return {**{k:site[k] for k in ("ast_path","instance","context","source","historical_status","flat_assignment_id")},
            "historical_residual":residual,"coverage":"candidate","candidate":candidate}

def test_matrix():
    a=sample();before=copy.deepcopy(a);result=m.reconcile(*a);row=result["rows"][0]
    assert row["status"]=="single_candidate" and row["candidate_producers"]==["pr97"]
    assert row["target_bindings"]=={"pr97":"exact_endpoint"}
    assert result["counts"]["cell_states"]=={"candidate":1,"refused":1,"not_observed_in_producer":1}
    assert row["producer_states"]["pr97"]["row_sha256"]==m.digest(a[5]["pr97"]["items"][0])
    assert row["producer_states"]["pr97"]["candidate_sha256"]==m.digest(a[5]["pr97"]["items"][0]["candidate"])
    assert result["producer_reports"]["pr97"]["report_sha256"]==m.digest(a[5]["pr97"])
    assert row["producer_states"]["pr96"]["reason"]=="outside_scope"
    assert row["producer_states"]["pr98"]=={"status":"not_observed_in_producer"}
    row["historical"]["target"]="changed";assert a==before

@pytest.mark.parametrize("kind,want",[("none","uncharacterized"),("multi","unresolved_multiple_candidates")])
def test_unresolved(kind,want):
    a=sample();rs=a[5];rs["pr98"]=copy.deepcopy(rs["pr97"])
    if kind=="none":rs["pr97"]=rs["pr96"];rs["pr98"]=rs["pr96"]
    row=m.reconcile(*a)["rows"][0]
    assert row["status"]==want and row["comparison"] is None

def test_inventory_outside():
    a=sample();ast,h,c,i,g,rs=a
    for j,cov in ((1,"assignment_local_position_candidates"),(2,"partial")):
        ast[str(j)]=copy.deepcopy(ast["a"])
        site={**c["items"][0],"ast_path":"/"+str(j),"flat_assignment_id":j}
        c["items"].append(site)
        g["bit_dependency_graph"]["items"].append({**g["bit_dependency_graph"]["items"][0],"assignment_id":j,"coverage":cov})
        g["bit_accesses"]["items"].append(copy.deepcopy(g["bit_accesses"]["items"][0]))
        rs["pr98"]["items"].append(exact_row(site,{},False))
    h["recovered_ids"]=[2]
    for j,cls in enumerate(("no_selection_syntax_in_operands","selection_gate_missed_syntax","unsupported_target")):
        site={**c["items"][0],"ast_path":"/omit"+str(j),"flat_assignment_id":None,
              "classification":cls,"historical_status":"unsupported_target" if j==2 else "selection_gate_negative",
              "call_argument_selection":j==1}
        c["items"].append(site)
        rs["pr98"]["items"].append(exact_row(site,{},False))
    c["counts"].update(ast_occurrences=6,classification={"captured":3,"no_selection_syntax_in_operands":1,
                      "selection_gate_missed_syntax":1,"unsupported_target":1})
    rs["pr98"]["counts"].update(roots=5,supported=5)
    result=m.reconcile(*a);part=result["inventory_partition"]
    assert part["flat_supported_ids"]==[1] and part["historically_recovered_ids"]==[2] and part["residual_ids"]==[0]
    assert len(part["uncaptured_occurrences"])==3 and sum(x["call_argument_selection"] for x in part["uncaptured_occurrences"])==1
    assert result["counts"]["producer_rows_outside_inventory"]==5
    assert result["counts"]["cell_states"]=={"candidate":1,"refused":1,"not_observed_in_producer":1}
    assert {x["classification"] for x in result["producer_reports"]["pr98"]["outside_partition"]}=={
        "historically_flat_supported","historically_recovered","no_selection_syntax_in_operands","selection_gate_missed_syntax","unsupported_target"}

def enum_types():
    return Types({"design":{"members":[{"kind":"Package","name":"cv32e40p_pkg","members":[
        {"kind":"EnumType","name":"FS_t","addr":12,"baseType":"logic[1:0]"},
        {"kind":"TypeAlias","name":"FS_t","addr":13,"target":"12 cv32e40p_pkg::FS_t"}]}]}})

@pytest.mark.parametrize("typ,sel,want",[
    ("logic",{"kind":"whole"},([],[0],"logic")),
    ("logic[31:0][63:0]",{"kind":"bit","index":31},([31],list(range(64)),"logic[31:0][63:0]")),
    ("logic[31:0]",{"kind":"range","msb":15,"lsb":8},([],list(range(8,16)),"logic[31:0]")),
    ("logic[31:0][31:0]",{"kind":"nested","selectors":[{"kind":"bit","index":3},{"kind":"range","msb":31,"lsb":16}]},([3],list(range(16,32)),"logic[31:0][31:0]")),
    ("13 cv32e40p_pkg::FS_t",{"kind":"whole"},([],[0,1],"logic[1:0]"))])
def test_coordinates(typ,sel,want):
    assert m.target_coordinates(typ,sel,enum_types())==want

@pytest.mark.parametrize("typ,sel",[
    ("bit",{"kind":"whole"}),("logic[2:0][1:0]",{"kind":"whole"}),
    ("logic[3:0]",{"kind":"bit","index":True}),("logic[3:0]",{"kind":"bit","index":4}),
    ("logic[3:0]",{"kind":"range","msb":0,"lsb":2}),("logic[3:0]",{"kind":"dynamic"}),
    ("logic[64:0]",{"kind":"whole"}),("99 cv32e40p_pkg::FS_t",{"kind":"whole"}),
    ("13 cv32e40p_pkg::FS_t",{"kind":"bit","index":0}),
    ("logic[31:0][31:0]",{"kind":"nested","selectors":[{"kind":"bit","index":32},{"kind":"range","msb":31,"lsb":16}]}),
    ("logic[31:0][31:0]",{"kind":"nested","selectors":[{"kind":"bit","index":3},{"kind":"bit","index":16}]}),
    ("logic[31:0][31:0]",{"kind":"nested","selectors":[None,{}]})])
def test_bad_coordinates(typ,sel):
    with pytest.raises(ValueError):m.target_coordinates(typ,sel,enum_types())

BAD=["duplicate","missing_history","duplicate_capture","fingerprint","owner","source",
    "wrong_target","wrong_bits","bool_bit","coverage","truncated","counts","reason","wrong_id","edge","edge_record",
    "constant","promoted","context","declared_type","expression_type","report_budget","row_budget","byte_budget",
    "destination_budget","bad_capture_class","ast_type","partition","bad_new_path","bad_new_residual","bad_new_status"]
@pytest.mark.parametrize("bad",BAD)
def test_fail_closed(bad,monkeypatch):
    a=sample();ast,h,c,i,g,rs=a;p=rs["pr97"];row=p["items"][0];t=row["candidate"]["target"]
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
    elif bad=="edge_record":g["bit_dependency_graph"]["edges"]=[{"assignment_id":0}]
    elif bad=="constant":g["bit_dependency_graph"]["items"][0]["constant_target_bits"]=[0]
    elif bad=="promoted":p["historical_graph_promoted"]=True
    elif bad=="context":row["procedure_kind"]="AlwaysFF"
    elif bad=="declared_type":t["declared_type"]="logic[4:0]"
    elif bad=="expression_type":t["expression_type"]="logic"
    elif bad=="report_budget":monkeypatch.setattr(m,"MAX_REPORTS",1)
    elif bad=="row_budget":monkeypatch.setattr(m,"MAX_ROWS",1)
    elif bad=="byte_budget":monkeypatch.setattr(m,"MAX_BYTES",1)
    elif bad=="destination_budget":monkeypatch.setattr(m,"MAX_DESTINATIONS",3)
    elif bad=="bad_capture_class":c["items"][0]["classification"]="other"
    elif bad=="ast_type":ast["a"]["right"]["type"]="logic"
    elif bad=="partition":h["recovered_ids"]=[0]
    else:
        p["items"][0]=exact_row(c["items"][0],row["candidate"])
        k,v={"bad_new_path":("ast_path","/other"),"bad_new_residual":("historical_residual",False),
             "bad_new_status":("historical_status","selection_gate_negative")}[bad]
        p["items"][0][k]=v
    with pytest.raises(ValueError):m.reconcile(*a)

def test_overlap_not_conflict():
    a=sample();ast,h,c,i,g,rs=a
    h["residual_ids"].append(1);h["rows"].append({**h["rows"][0],"assignment_id":1})
    ast["b"]=copy.deepcopy(ast["a"])
    c["items"].append({**c["items"][0],"ast_path":"/b","flat_assignment_id":1})
    c["counts"].update(ast_occurrences=2,classification={"captured":2})
    g["bit_dependency_graph"]["items"].append({**g["bit_dependency_graph"]["items"][0],"assignment_id":1})
    g["bit_accesses"]["items"].append(copy.deepcopy(g["bit_accesses"]["items"][0]))
    rs["pr97"]["items"].append({**rs["pr97"]["items"][0],"flat_assignment_id":1})
    rs["pr97"]["counts"].update(roots=2,supported=2)
    r=m.reconcile(*a)
    assert r["counts"]["overlapping_destination_coordinates"]==4 and r["counts"]["distinct_destination_coordinates"]==4
    assert all(x["assignment_ids"]==[0,1] and x["status"]=="multiple_residual_occurrences_not_writer_conflict"
               for x in r["destination_overlaps"])

def test_mutation_gate(monkeypatch):
    ast,h,c,i,g,rs=sample()
    monkeypatch.setattr(m,"audit_residuals",lambda *_:h)
    monkeypatch.setattr(m,"audit_capture",lambda *_:c)
    def mutate(ast,*_):ast["changed"]=True;return rs["pr97"]
    with pytest.raises(ValueError,match="reference_mutated_by_pr97"):
        m.audit_consolidated(ast,i,g,{"pr97":mutate})

def coadmission():
    a=sample();ast,h,c,i,g,rs=a
    typ="logic[31:0][31:0]";word="logic[31:0]";target=h["rows"][0]["target"]
    i["signals"][0]["type"]=typ;h["rows"][0].update(lhs_type=word,rhs_type=word)
    ast["a"]["left"]["type"]=ast["a"]["right"]["type"]=word
    g["bit_accesses"]["items"][0]["target_selection"]={"kind":"bit","index":3}
    ca={"family":"literal_zero","relation":"statement_local_constant_conversion_candidate","permanent_constant":"not_inferred",
        "potential_pairs":0,"value":0,"leaf_width":32,"values_lsb_first":[0]*32,
        "target":{"signal":target,"declared_type":typ,"expression_type":word,"outer_packed_indices":[3],"bits_lsb_first":list(range(32))}}
    cb={"family":"literal_expression","permanent_constant":"not_inferred","potential_pairs":0,
        "source_domain":"bit","result_domain":"logic","state_map":{"0":"0","1":"1"},
        "source_type":"bit[31:0]","result_type":word,"width":32,"coordinate_space":"expression_relative",
        "source_values_lsb_first":["0"]*32,"result_values_lsb_first":["0"]*32}
    r=rs["pr97"];r["items"][0]["candidate"]=ca
    q=copy.deepcopy(r);q["items"]=[{**exact_row(c["items"][0],cb),"source_type":"bit[31:0]","result_type":word}]
    a[5]={"pr115":r,"pr118":q};return a

def test_local_vector():
    r=m.reconcile(*coadmission());row=r["rows"][0]
    assert row["status"]=="multiple_candidates_local_value_agreement"
    assert row["target_bindings"]["pr118"]=="expression_relative_occurrence_only"
    assert row["comparison"]["positions_compared"]==32 and row["comparison"]["semantic_equivalence"]=="not_proven"
    assert r["counts"]["local_vector_positions_compared"]==32
    assert r["counts"]["residual_ids"]==1 and r["counts"]["cell_states"]=={"candidate":2}

@pytest.mark.parametrize("bad",["value","bool","source","result","width","state","expression_target","permanent","scope","lane"])
def test_local_vector_refusals(bad):
    a=coadmission();ca=a[5]["pr115"]["items"][0]["candidate"];cb=a[5]["pr118"]["items"][0]["candidate"]
    if bad=="value":ca["values_lsb_first"][0]=1
    elif bad=="bool":ca["values_lsb_first"][0]=False
    elif bad=="source":cb["source_values_lsb_first"][0]="1"
    elif bad=="result":cb["result_values_lsb_first"][0]="1"
    elif bad=="width":cb["width"]=31
    elif bad=="state":cb["state_map"]["1"]="0"
    elif bad=="expression_target":cb["target"]=ca["target"]
    elif bad=="permanent":ca["permanent_constant"]="inferred"
    elif bad=="scope":cb["coordinate_space"]="target_absolute"
    elif bad=="lane":ca["target"]["outer_packed_indices"]=[2]
    with pytest.raises(ValueError):m.reconcile(*a)

@pytest.mark.parametrize("producer,c,typ,outer,bits,canonical,binding",[
    ("pr119",{"target":"top.a","target_bit":3,"pairs":[{"target":"top.a","target_bit":3}]},"logic[31:0]",[],[3],"logic[31:0]","selected_scalar_native_positions"),
    ("pr140",{"target":"top.a","bit":3,"pairs":[{"target":"top.a","target_bit":3}]},"logic[31:0]",[],[3],"logic[31:0]","selected_scalar_native_positions"),
    ("pr125",{"target":"top.a","pairs":[{"target":"top.a","target_bit":0},{"target":"top.a","target_bit":1}]},"logic[1:0]",[],[0,1],"logic[1:0]","whole_native_positions"),
    ("pr121",{"target":"top.a","outer_index":2,"pairs":[{"target":"top.a","target_packed_indices":[2],"target_bit":1}],"local_values":[{"target":"top.a","target_packed_indices":[2],"target_bit":0}]},"logic[3:0][1:0]",[2],[0,1],"logic[3:0][1:0]","packed_lane_native_positions"),
    ("pr117",{"target":{"signal":"top.a","type":"cv32e40p_pkg::FS_t","bits_lsb_first":[0,1]}},"13 cv32e40p_pkg::FS_t",[],[0,1],"logic[1:0]","exact_enum_layout"),
    ("pr143",{"family":"generated_event_reduce","target":{"signal":"top.a","bit":3}},"logic[31:0]",[],[3],"logic[31:0]","selected_scalar_logic_target")])
def test_native_adapters(producer,c,typ,outer,bits,canonical,binding):
    h={"target":"top.a","lhs_type":typ if not outer else "logic[1:0]"}
    assert m.candidate_target(producer,{"candidate":c},h,typ,outer,bits,canonical)==binding
    changed=copy.deepcopy(c)
    if isinstance(changed["target"],dict):changed["target"]["signal"]="other"
    else:changed["target"]="other"
    with pytest.raises(ValueError):m.candidate_target(producer,{"candidate":changed},h,typ,outer,bits,canonical)

@pytest.mark.parametrize("bad",[None,"input","report","digest","status","ambiguous"])
def test_sibling_gate(tmp_path,bad):
    import hashlib
    run=tmp_path/"pr95"/"run-a";run.mkdir(parents=True)
    obj={"example":1};detail=run/"core.json";detail.write_text(json.dumps(obj))
    before={"file":"abc"}
    row={"name":"core","input_sha256":before.copy(),"detail_file":"core.json",
         "detail_sha256":hashlib.sha256(detail.read_bytes()).hexdigest()}
    summary={"status":"passed","cases":[row]}
    if bad=="input":row["input_sha256"]={"file":"wrong"}
    elif bad=="report":obj={"example":2}
    elif bad=="digest":row["detail_sha256"]="wrong"
    elif bad=="status":summary["status"]="failed"
    elif bad=="ambiguous":
        other=tmp_path/"pr95"/"run-b";other.mkdir();(other/"summary.json").write_text(json.dumps(summary))
    (run/"summary.json").write_text(json.dumps(summary))
    if bad is None:assert compare_sibling(tmp_path,"pr95",obj,before)["exact"] is True
    else:
        with pytest.raises(AssertionError):compare_sibling(tmp_path,"pr95",obj,before)
