"""Independent policy, frontier and structural hint boundary tests."""
import copy
import json
import sys
import pytest
from rtlprep import knowledge_frontier as f
from rtlprep import knowledge_query as q
from rtlprep import __main__ as cli
from rtlprep.mcp_data import ReadOnlyRtl
from test_knowledge_pr131 import snapshot,save


def graph():
    return {"schema_version":1,"top":"top","source_fingerprint":"fp",
            "nodes":["top.op","top.up","top.clk","top.a","top.en","top.mem","top.q","top.other"],
            "edges":[{"source":"top.up","target":"top.op","kind":"data","sequential":False},
                     {"source":"top.clk","target":"top.op","kind":"event","sequential":True},
                     {"source":"top.other","target":"top.up","kind":"data","sequential":False},
                     {"source":"top.up","target":"top.a","kind":"port_input","sequential":False},
                     {"source":"top.other","target":"top.en","kind":"control","sequential":True},
                     {"source":"top.other","target":"top.mem","kind":"data","sequential":True}]}


def sel(s=None,**kw):
    return f.query_frontier(s if s is not None else snapshot(),
                            **({"mode":"strict","category":"selection_composition","assignment_id":0}|kw))


def nba(s=None,**kw):
    return f.query_frontier(s if s is not None else snapshot(),
                            **({"mode":"strict","category":"packed_nba","target":"top.mem","outer_index":1}|kw))


def test_strict_selection():
    r=sel()
    assert r["root_status"]=="characterized_local_candidate"
    assert r["frontiers"]==[{"frontier_id":0,"signal":"top.op","outer_packed_indices":[],
         "bits_lsb_first":[0],"role":"positional","stop_reason":"local_coordinate_scope_end",
         "exploration_eligible":True}]
    assert r["structural_hints"]=={"status":"disabled_in_strict_mode","total":None,"offset":0,"next_offset":None,"items":[]}
    assert r["typed_composition"]==r["transitive_traversal"]=="not_performed"
    assert r["limits"]==q.LIMITS


def test_strict_nba():
    r=nba()
    assert r["root_status"]=="characterized_local_candidate"
    by_role={p["role"]:p for p in r["frontiers"]} # event role occurs twice
    assert by_role["sampled_word"]["signal"]=="top.a"
    assert by_role["sampled_word"]["valuation_indices"]==[1]
    assert by_role["previous_word"]["outer_packed_indices"]==[1]
    assert by_role["previous_word"]["valuation_indices"]==[0]
    assert not by_role["previous_word"]["exploration_eligible"]
    assert by_role["guard"]["stop_reason"]=="guard_feasibility_not_proven"
    assert len([p for p in r["frontiers"] if p["role"]=="event"])==2
    assert all(not p["exploration_eligible"] for p in r["frontiers"] if p["role"]=="event")


@pytest.mark.parametrize("kind,reason,status",[
    ("refusal","producer_refused","refused"),("unknown_id","assignment_not_observed_in_channel","unknown"),
    ("absent_selection","channel_not_published","not_published"),("absent_nba","channel_not_published","not_published"),
    ("other_target","outside_explicit_packed_target","unknown"),("unobserved","unobserved_lane_not_hold","unknown"),
    ("outside_lane","outside_reported_lane_domain","unknown")])
def test_stops(kind,reason,status):
    if kind=="refusal": r=sel(mode="exploratory",assignment_id=1)
    elif kind=="unknown_id": r=sel(mode="exploratory",assignment_id=999)
    elif kind=="absent_selection": r=sel(snapshot(selection=False),mode="exploratory")
    elif kind=="absent_nba": r=nba(snapshot(nba=False),mode="exploratory")
    elif kind=="other_target": r=nba(mode="exploratory",target="top.other")
    elif kind=="unobserved": r=nba(mode="exploratory",outer_index=0)
    else: r=nba(mode="exploratory",outer_index=2)
    assert (r["root_status"],r["stop_reason"])==(status,reason)
    assert r["frontiers"]==[] and r["structural_hints"]["total"] is None
    assert r["structural_hints"]["status"]=="no_characterized_root"
    assert (r["record"] is not None)==(kind=="refusal")


def test_graph_absent():
    r=sel(mode="exploratory")
    assert r["structural_hints"]["status"]=="graph_not_configured"
    assert r["structural_hints"]["total"] is None
    assert r["frontiers"]==sel()["frontiers"]


def test_exploratory_edges_and_paging():
    s=snapshot();g=graph();h=s["input_sha256"]["rtl_dependencies.json"]
    before=copy.deepcopy((s,g))
    a=sel(s,mode="exploratory",graph=g,graph_sha256=h,limit=1)
    b=sel(s,mode="exploratory",graph=g,graph_sha256=h,limit=1,offset=1)
    assert a["frontiers"]==b["frontiers"]==sel(s)["frontiers"]
    assert a["record"]==b["record"]==sel(s)["record"]
    assert a["structural_hints"]["total"]==b["structural_hints"]["total"]==2
    assert a["structural_hints"]["next_offset"]==1 and b["structural_hints"]["next_offset"] is None
    hints=a["structural_hints"]["items"]+b["structural_hints"]["items"]
    assert [x["edge"] for x in hints]==g["edges"][:2]
    assert [x["stop_reason"] for x in hints]==["signal_level_not_coordinate_proof","event_edge_not_data"]
    assert all(x["coordinate_mapping"] is None and x["guaranteed_cycles"] is None for x in hints)
    a["frontiers"][0]["signal"]="changed";hints[0]["edge"]["source"]="changed"
    assert (s,g)==before


def test_nba_exploratory_no_hold_or_event_traversal():
    s=snapshot();g=graph();g["nodes"].append("top.rst")
    r=nba(s,mode="exploratory",graph=g,graph_sha256=s["input_sha256"]["rtl_dependencies.json"])
    assert [x["edge"] for x in r["structural_hints"]["items"]]==g["edges"][3:5]
    assert [x["stop_reason"] for x in r["structural_hints"]["items"]]==[
        "port_binding_not_coordinate_proof","sequential_edge_not_cycle_proof"]
    assert all(x["edge"]["target"]!="top.mem" for x in r["structural_hints"]["items"])


def test_published_empty():
    s=snapshot();g=graph();g["edges"]=[]
    r=sel(s,mode="exploratory",graph=g,graph_sha256=s["input_sha256"]["rtl_dependencies.json"])
    assert r["structural_hints"]["status"]=="published_signal_level_hints"
    assert r["structural_hints"]["total"]==0 and r["structural_hints"]["items"]==[]


@pytest.mark.parametrize("kw",[{"mode":"auto"},{"category":"other"},{"assignment_id":None},
    {"assignment_id":True},{"assignment_id":-1},{"target":"top.q"},{"outer_index":0},{"limit":0},
    {"limit":101},{"limit":True},{"offset":-1},{"offset":False},{"graph":{}}])
def test_bad_query(kw):
    with pytest.raises(ValueError): sel(**kw)


@pytest.mark.parametrize("kw",[{"target":None},{"target":""},{"outer_index":None},{"outer_index":32},
    {"outer_index":True},{"assignment_id":0}])
def test_bad_nba_query(kw):
    with pytest.raises(ValueError): nba(**kw)


@pytest.mark.parametrize("bad",["hash","top","fingerprint","schema","nodes","edge","kind","sequential","endpoint"])
def test_bad_graph(bad):
    s=snapshot();g=graph();h=s["input_sha256"]["rtl_dependencies.json"]
    if bad=="hash": h="b"*64
    elif bad=="top": g["top"]="other"
    elif bad=="fingerprint": g["source_fingerprint"]="other"
    elif bad=="schema": g["schema_version"]=True
    elif bad=="nodes": g["nodes"].append("top.op")
    elif bad=="edge": g["edges"][0]["source"]="missing"
    elif bad=="kind": g["edges"][0]["kind"]="unknown"
    elif bad=="sequential": g["edges"][0]["sequential"]=1
    else:
        g["nodes"].remove("top.op");g["edges"]=g["edges"][2:]
    with pytest.raises(ValueError): sel(s,mode="exploratory",graph=g,graph_sha256=h)


def test_response_budget(monkeypatch):
    s=snapshot();g=graph();h=s["input_sha256"]["rtl_dependencies.json"]
    kw={"mode":"exploratory","graph":g,"graph_sha256":h}
    one=sel(s,limit=1,**kw)
    monkeypatch.setattr(f,"MAX_RESPONSE_BYTES",len(f._compact_bytes(one)))
    assert sel(s,limit=1,**kw)==one
    with pytest.raises(ValueError,match="response byte budget"): sel(s,limit=2,**kw)


def test_cli_mcp_backend(tmp_path,monkeypatch,capsys):
    gp=save(tmp_path/"graph.json",graph());s=snapshot()
    s["input_sha256"]["rtl_dependencies.json"]=q.file_sha(gp)
    sp=save(tmp_path/"snapshot.json",s)
    api=ReadOnlyRtl(knowledge_file=sp,graph_file=gp)
    assert api.capabilities()["knowledge_frontier_modes"]==["strict","exploratory"]
    assert api.capabilities()["knowledge_frontier_bound_graph"]
    monkeypatch.setattr(sys,"argv",["rtlprep","knowledge-frontier",str(sp),"--mode","exploratory",
        "--category","selection_composition","--assignment-id","0","--graph",str(gp)])
    assert cli.main()==0
    assert json.loads(capsys.readouterr().out)==api.knowledge_frontier("exploratory","selection_composition",0)
    gp.unlink()
    assert api.knowledge_frontier("exploratory","selection_composition",0)["structural_hints"]["total"]==2


def test_graph_exact_bytes(tmp_path):
    gp=save(tmp_path/"graph.json",graph());s=snapshot()
    s["input_sha256"]["rtl_dependencies.json"]=q.file_sha(gp)
    sp=save(tmp_path/"snapshot.json",s)
    assert f.load_bound_graph(gp,s)[0]==graph()
    gp.write_text(gp.read_text()+"\n")
    with pytest.raises(ValueError,match="provenance mismatch"): f.load_bound_graph(gp,s)
    with pytest.raises(ValueError): ReadOnlyRtl(knowledge_file=sp,graph_file=gp)


def test_no_knowledge(tmp_path):
    api=ReadOnlyRtl(reports_dir=tmp_path)
    assert api.capabilities()["knowledge_frontier_modes"]==[]
    with pytest.raises(ValueError,match="non configuré"): api.knowledge_frontier("strict","selection_composition",0)
