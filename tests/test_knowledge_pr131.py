"""Public snapshot integrity, filters, fail-closed boundaries, CLI/API parity."""
import copy
import json
import sys
import pytest
from rtlprep import knowledge_query as q
from rtlprep import __main__ as cli
from rtlprep.mcp_data import ReadOnlyRtl


def selection_report():
    path="/design/members/0/assignment"
    c={"family":"package_enum_bit","target":{"signal":"top.q"},
       "model":{"source":"top.op","selected_bit":0},"pairs":[{"source":"top.op","source_bit":0,
          "source_packed_indices":[],"target":"top.q","target_bit":0,"target_packed_indices":[],"role":"positional"}],
       "potential_pairs":1,"model_domain":"defined_binary_inputs_only",
       "guard_feasibility":"not_proven","priority":"not_proven","timing":"not_proven",
       "functional_influence":"not_proven","permanent_constant":"not_inferred"}
    base={"instance":"top","context":"continuous","source":{"file":"top.sv","line":10},
          "historical_status":"captured","historical_residual":True,"family":"package_enum_bit"}
    return {"schema_version":1,"scope":"bounded_selection_composition","historical_replay_exact":True,
            "historical_graph_promoted":False,"new_historical_edges":0,"functional_influence":"not_proven",
            "design_coverage":"not_measured","items":[dict(base,ast_path=path,flat_assignment_id=0,
               coverage="selection_composition_candidates",candidate=c),
               dict(base,ast_path="/design/members/1/assignment",flat_assignment_id=1,coverage="partial",reason="unsupported")],
            "counts":{"roots":2,"supported":1,"partial":1,"supported_residual":1,
               "supported_by_family":{"package_enum_bit":1},"potential_pairs":1,"truncated":False},
            "partial_reasons":{"unsupported":1}}


def nba_report():
    path="/design/members/2";loc=path+"/body/expr"
    act={"kind":"sampled_word","source":"top.a","bits_lsb_first":list(range(32)),
         "ast_path":loc,"flat_assignment_id":2,"source_location":{"file":"top.sv","line":20}}
    row={"target":"top.mem","outer_index":1,"bits_lsb_first":list(range(32)),
         "events":[{"edge":"PosEdge","signal":"top.clk"},{"edge":"NegEdge","signal":"top.rst"}],
         "guard_coordinates":[{"signal":"top.en","bit":1}],
         "truth_table":[{"levels":[0],"action":{"kind":"local_hold"},"ordered_writes":[],"overwritten_writes":[]},
                        {"levels":[1],"action":copy.deepcopy(act),"ordered_writes":[loc],"overwritten_writes":[]}],
         "write_sites":[act],"event_steps":1,"guaranteed_cycles":None,"process_ast_path":path}
    return {"schema_version":1,"scope":"explicit_packed_word_binary_event_local","historical_replay_exact":True,
            "historical_graph_promoted":False,"new_historical_edges":0,"functional_influence":"not_proven",
            "design_coverage":"not_measured","global_writer_completeness":"not_proven","guard_feasibility":"not_proven",
            "model_domain":"defined_binary_inputs_only","guaranteed_cycles":None,"target":"top.mem",
            "observed_lanes":[1],"unobserved_lanes":[0],"items":[row],
            "counts":{"processes":1,"write_sites":1,"truth_rows":2}}


def snapshot(*,selection=True,nba=True):
    channels={}
    for enabled,name,producer,report in ((selection,"selection_composition","PR129",selection_report()),
                                         (nba,"packed_nba","PR130",nba_report())):
        if enabled: channels[name]={"producer":producer,"report":report,"report_sha256":q.digest(report)}
    return {"schema_version":1,"scope":q.SCHEMA,"top":"top","source_fingerprint":"fp",
            "input_sha256":{k:"a"*64 for k in q.INPUTS},"channels":channels,"limits":dict(q.LIMITS)}


def save(path,value):
    path.write_text(json.dumps(value),encoding="utf-8")
    return path


def test_selection_filters():
    s=q.validate(snapshot())
    first=q.query_knowledge(s,category="selection_composition",limit=1)
    assert (first["total"],first["next_offset"],first["items"][0]["target"])==(2,1,"top.q")
    second=q.query_knowledge(s,category="selection_composition",offset=1,limit=1)
    assert second["items"][0]["status"]=="refused" and second["items"][0]["target"] is None
    assert second["next_offset"] is None
    assert q.query_knowledge(s,category="selection_composition",assignment_id=1)["items"]==second["items"]
    assert q.query_knowledge(s,category="selection_composition",target="top.q")["total"]==1
    assert q.query_knowledge(s,category="selection_composition",target="q")["total"]==0


def test_nba_and_missing():
    s=q.validate(snapshot())
    page=q.query_knowledge(s,category="packed_nba",target="top.mem",outer_index=1)
    assert page["total"]==1 and page["items"][0]["payload"]==nba_report()["items"][0]
    assert page["limits"]["guaranteed_cycles"] is None
    assert q.query_knowledge(s,category="packed_nba",outer_index=0)["total"]==0
    missing=q.query_knowledge(q.validate(snapshot(nba=False)),category="packed_nba")
    assert missing["total"] is None and missing["channel_status"]=="not_published"
    page["items"][0]["payload"]["target"]="changed"
    page["input_sha256"][q.INPUTS[0]]="changed"
    assert s==snapshot()


@pytest.mark.parametrize("kwargs",[
    {"category":"bad"},{"target":""},{"status":"proven"},{"limit":0},{"limit":101},
    {"limit":True},{"offset":-1},{"offset":False},{"outer_index":1},{"assignment_id":True},
    {"category":"packed_nba","assignment_id":0},{"category":"packed_nba","outer_index":32}])
def test_bad_query(kwargs):
    with pytest.raises(ValueError):
        q.query_knowledge(snapshot(),**({"category":"selection_composition"}|kwargs))


@pytest.mark.parametrize("bad",["schema","fingerprint","hash","claim","digest","producer","count","duplicate",
    "pair","candidate_claim","refusal","nba_count","nba_duplicate","nba_level","nba_action","nba_order",
    "nba_cycle","nba_lane","nba_event","nba_site","unknown_channel"])
def test_bad_snapshot(bad):
    s=snapshot();c=s["channels"]["selection_composition"];n=s["channels"]["packed_nba"]
    a=c["report"];b=n["report"];row=b["items"][0]
    if bad=="schema": s["schema_version"]=True
    elif bad=="fingerprint": s["source_fingerprint"]=""
    elif bad=="hash": s["input_sha256"][q.INPUTS[0]]="bad"
    elif bad=="claim": s["limits"]["functional_influence"]="proven"
    elif bad=="digest": c["report_sha256"]="0"*64
    elif bad=="producer": c["producer"]="PR999"
    elif bad=="count": a["counts"]["supported"]=2
    elif bad=="duplicate": a["items"][1]["ast_path"]=a["items"][0]["ast_path"]
    elif bad=="pair": a["items"][0]["candidate"]["pairs"][0]["source_bit"]=32
    elif bad=="candidate_claim": a["items"][0]["candidate"]["functional_influence"]="proven"
    elif bad=="refusal": a["items"][1]["candidate"]={}
    elif bad=="nba_count": b["counts"]["truth_rows"]=1
    elif bad=="nba_duplicate": row["truth_table"][1]["levels"]=[0]
    elif bad=="nba_level": row["truth_table"][1]["levels"]=[True]
    elif bad=="nba_action": row["truth_table"][1]["action"]={"kind":"local_hold"}
    elif bad=="nba_order": row["truth_table"][1]["overwritten_writes"]=["bad"]
    elif bad=="nba_cycle": row["guaranteed_cycles"]=1
    elif bad=="nba_lane": b["unobserved_lanes"]=[1]
    elif bad=="nba_event": row["events"][1]["signal"]="top.clk"
    elif bad=="nba_site": row["write_sites"][0]["ast_path"]="/design/members/99"
    else: s["channels"]["other"]=c
    if bad!="digest":
        for x in (c,n): x["report_sha256"]=q.digest(x["report"])
    with pytest.raises(ValueError): q.validate(s)


def test_budgets(tmp_path,monkeypatch):
    p=save(tmp_path/"snapshot.json",snapshot())
    assert q.load_snapshot(p)==snapshot()
    one=q.query_knowledge(snapshot(),category="selection_composition",limit=1)
    monkeypatch.setattr(q,"MAX_RESPONSE_BYTES",len(q._compact_bytes(one)))
    assert q.query_knowledge(snapshot(),category="selection_composition",limit=1)==one
    with pytest.raises(ValueError,match="response byte budget"):
        q.query_knowledge(snapshot(),category="selection_composition",limit=2)
    monkeypatch.setattr(q,"MAX_SNAPSHOT_BYTES",8)
    with pytest.raises(ValueError,match="byte budget"): q.load_snapshot(p)


def test_cli_backend_parity(tmp_path,monkeypatch,capsys):
    p=save(tmp_path/"snapshot.json",snapshot())
    api=ReadOnlyRtl(knowledge_file=p)
    assert api.capabilities()["top"]=="top" and api.capabilities()["knowledge_available"]
    assert api.capabilities()["knowledge_bound_artifacts"]==[]
    monkeypatch.setattr(sys,"argv",["rtlprep","knowledge",str(p),"--category","packed_nba","--outer-index","1"])
    assert cli.main()==0
    assert json.loads(capsys.readouterr().out)==api.knowledge("packed_nba",outer_index=1)
    p.unlink()
    assert api.knowledge("packed_nba")["total"]==1


def test_absent_and_mismatched(tmp_path):
    api=ReadOnlyRtl(reports_dir=tmp_path)
    assert not api.capabilities()["knowledge_available"]
    with pytest.raises(ValueError,match="non configuré"): api.knowledge("packed_nba")
    p=save(tmp_path/"snapshot.json",snapshot())
    idx=save(tmp_path/"index.json",{"schema_version":1,"top":"top","source_fingerprint":"fp"})
    with pytest.raises(ValueError,match="incompatibles"):
        ReadOnlyRtl(knowledge_file=p,index_file=idx)
    s=snapshot();s["input_sha256"]["rtl_index.json"]=q.file_sha(idx);save(p,s)
    assert ReadOnlyRtl(knowledge_file=p,index_file=idx).capabilities()["knowledge_bound_artifacts"]==["rtl_index.json"]


def test_no_overwrite(tmp_path):
    p=save(tmp_path/"out.json",{"previous":True});before=p.read_bytes()
    with pytest.raises(ValueError,match="output already exists"): q.export_snapshot(tmp_path,p)
    assert p.read_bytes()==before


@pytest.mark.parametrize("kwargs",[{"selection":False},{"packed_owner":"top"},{"packed_target":"top.mem"},
                                    {"packed_owner":"top","packed_target":"other.mem"}])
def test_bad_build(tmp_path,kwargs):
    with pytest.raises(ValueError): q.build_snapshot(tmp_path,**kwargs)
