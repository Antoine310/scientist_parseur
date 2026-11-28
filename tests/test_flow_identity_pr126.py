"""Independent synthetic scope/omission regressions, no EDA claim."""
import pytest
from rtlprep import flow
from rtlprep.flow import build_register_flow
from rtlprep.sequential import build_sequential_candidates
from rtlprep.intercycle import build_intercycle_dependencies


def n(kind, **kw):
    return {"kind": kind, **kw}


def ref(name, addr):
    return n("NamedValue", symbol=f"{addr} {name}")


def decl(name, addr):
    return n("Variable", name=name, addr=addr, type="logic")


def assign(lhs, rhs):
    return n("ExpressionStatement", expr=n("Assignment", left=lhs, right=rhs,
                                           isNonBlocking=True))


def ff(body, event=None):
    return n("ProceduralBlock", procedureKind="AlwaysFF", body=n(
        "Timed", timing=n("SignalEvent", edge="PosEdge", expr=event or ref("clk", 11)), stmt=body))


def ast(body, *, scoped=True, inactive=False):
    members = [decl("src", 1), decl("en", 2), decl("clk", 3), decl("q", 4)]
    local = [decl("src", 9), decl("en", 10), decl("clk", 11), decl("q", 12), body]
    if scoped:
        members.append(n("GenerateBlock", name="g", isUninstantiated=inactive, members=local))
    else:
        members.append(body)
    return {"design": n("Root", members=[n("Instance", name="top",
        body=n("InstanceBody", name="top", members=members))])}


def run(a):
    f = build_register_flow(a, expected_top="top")
    q = build_sequential_candidates(f)
    t = build_intercycle_dependencies(q)
    return f, q, t


@pytest.mark.parametrize("target,addr,expected", [("q",4,"top.q"),("q",12,"top.g.q")])
def test_exact_scope_across_views(target,addr,expected):
    body = n("Conditional", conditions=[{"expr":ref("en",10)}],
             ifTrue=assign(ref(target,addr),ref("src",9)))
    f,q,t = run(ast(ff(body)))
    assert f["identity_policy"] == q["identity_policy"] == t["identity_policy"] == "exact_semantic_address"
    r=f["items"][0]
    assert r["target"]==expected
    assert r["events"]==[{"edge":"PosEdge","signal":"top.g.clk"}]
    assert r["paths"][0]["guards"][0]["condition"]["path"]=="top.g.en"
    assert r["paths"][0]["last_nonblocking_write"]["rhs"]["path"]=="top.g.src"
    assert q["items"][0]["paths"][0]["transition_candidate"]["rhs"]["path"]=="top.g.src"
    assert t["items"][0]["paths"][0]["data_sources"]==["top.g.src"]
    assert t["items"][0]["paths"][0]["control_sources"]==["top.g.en"]
    assert t["items"][0]["paths"][1]["relation"]=="local_hold_candidate"
    assert f["process_inventory"][0]["status"]=="complete"


@pytest.mark.parametrize("kind", ["ElementSelect","RangeSelect","MemberAccess","Concatenation"])
def test_selected_target_is_partial_not_whole(kind):
    lhs=ref("q",12)
    lhs=n(kind,operands=[lhs]) if kind=="Concatenation" else n(kind,value=lhs)
    f,q,t=run(ast(ff(assign(lhs,ref("src",9)))))
    assert f["counts"]["nonwhole_target_assignments"]==1
    assert f["counts"]["partial_processes"]==1
    assert f["process_inventory"][0]["target_bases"]==["top.g.q"]
    for report in (f,q,t):
        assert report["items"][0]["target"]=="top.g.q"
        assert report["items"][0]["coverage"]=="partial"
        assert report["items"][0]["paths"]==[]
        assert report["counts"]["nonwhole_target_assignments"]==1


@pytest.mark.parametrize("bad", ["missing","wrong_name","wrong_address","nondecimal","ambiguous","unindexed"])
def test_unresolved_target_visible_without_invented_row(bad):
    lhs=ref("q",12); a=ast(ff(assign(lhs,ref("src",9))))
    members=a["design"]["members"][0]["body"]["members"]
    if bad=="missing": del lhs["symbol"]
    elif bad=="wrong_name": lhs["symbol"]="12 src"
    elif bad=="wrong_address": lhs["symbol"]="999 q"
    elif bad=="nondecimal": lhs["symbol"]="abc q"
    elif bad=="ambiguous": members[0]["addr"]=12
    elif bad=="unindexed": members[-1]["members"][3]["kind"]="Parameter"
    f,q,t=run(a)
    assert f["counts"]["always_ff_seen"]==f["counts"]["partial_processes"]==1
    assert f["counts"]["processes_without_resolved_target"]==1
    assert f["process_inventory"][0]["unresolved_target_assignments"]==1
    assert f["process_inventory"][0]["status"]=="partial"
    assert all(r["items"]==[] and r["counts"]["unresolved_target_assignments"]==1 for r in (f,q,t))


@pytest.mark.parametrize("field", ["rhs","guard","event"])
def test_unresolved_reference_does_not_fallback(field):
    bad=ref("src",999)
    body=assign(ref("q",12),bad if field=="rhs" else ref("src",9))
    if field=="guard":
        body=n("Conditional",conditions=[{"expr":bad}],ifTrue=body)
    f,q,t=run(ast(ff(body,bad if field=="event" else None)))
    if field=="rhs":
        assert q["items"][0]["paths"][0]["transition_candidate"]["kind"]=="unknown_rhs"
    else:
        assert f["items"][0]["coverage"]=="partial"
    assert t["items"][0]["coverage"]=="partial"
    assert t["items"][0]["paths"]==[]


def test_selected_and_whole_same_target_cannot_prove_priority():
    body=n("List",list=[assign(ref("q",12),ref("src",9)),
                       assign(n("ElementSelect",value=ref("q",12)),ref("src",1))])
    f,q,t=run(ast(ff(body)))
    assert f["counts"]["captured"]==1
    assert f["items"][0]["hold_candidate"]=="unknown"
    assert all(r["items"][0]["paths"]==[] for r in (f,q,t))


def test_partial_concat_preserves_known_base_and_unknown():
    lhs=n("Concatenation",operands=[ref("q",12),ref("q",999)])
    f,q,t=run(ast(ff(assign(lhs,ref("src",9)))))
    assert f["process_inventory"][0]["unresolved_target_assignments"]==1
    assert f["items"][0]["target"]=="top.g.q"
    assert t["items"][0]["coverage"]=="partial"


def test_no_write_process_is_distinct_from_unresolved():
    f,q,t=run(ast(ff(n("Empty"))))
    assert f["counts"]["processes_without_writes"]==1
    assert f["counts"]["partial_processes"]==0
    assert f["process_inventory"][0]["status"]=="no_explicit_writes_in_supported_process"
    assert f["counts"]["unresolved_target_assignments"]==0


def test_unsupported_no_target_is_partial():
    f,_,_=run(ast(ff(n("Wait"))))
    assert f["counts"]["partial_processes"]==1
    assert f["process_inventory"][0]["reason"]=="unsupported_statement_Wait"


def test_inactive_generate_not_counted():
    f,_,_=run(ast(ff(assign(ref("q",12),ref("src",9))),inactive=True))
    assert f["counts"]["always_ff_seen"]==0
    assert f["process_inventory"]==[]


@pytest.mark.parametrize("limit", [1,2,4])
def test_probe_budget_propagates(monkeypatch,limit):
    monkeypatch.setattr(flow,"MAX_PROBE_NODES",limit)
    f,q,t=run(ast(ff(assign(ref("q",12),ref("src",9)))))
    assert f["counts"]["probe_truncated_processes"]==1
    assert all(r["counts"]["truncated"] for r in (f,q,t))
    assert f["process_inventory"][0]["status"]=="partial"
    assert f["process_inventory"][0]["reason"]=="target_probe_budget"


def test_legacy_policy_is_explicit():
    a=ast(ff(assign(ref("q",4),ref("src",1)),ref("clk",3)),scoped=False)
    for d in a["design"]["members"][0]["body"]["members"]:
        d.pop("addr",None)
    f,q,t=run(a)
    assert f["identity_policy"]=="legacy_addressless_unique_name"
    assert q["identity_policy"]==t["identity_policy"]==f["identity_policy"]
    assert f["items"][0]["target"]=="top.q"


def test_addressed_ast_never_falls_back_to_unaddressed_name():
    a=ast(ff(assign(ref("q",12),ref("src",9))))
    a["design"]["members"][0]["body"]["members"][-1]["members"][3].pop("addr")
    f,_,_=run(a)
    assert f["identity_policy"]=="exact_semantic_address"
    assert f["items"]==[]
    assert f["counts"]["unresolved_target_assignments"]==1


def test_old_snapshot_has_no_invented_zero_counts():
    old={"schema_version":1,"items":[],"counts":{"truncated":False}}
    q=build_sequential_candidates(old)
    t=build_intercycle_dependencies(q)
    assert q["identity_policy"]==t["identity_policy"]=="legacy_unverified"
    assert "unresolved_target_assignments" not in t["counts"]


def test_mcp_publishes_unresolved_count_and_identity_policy(tmp_path):
    import json
    from rtlprep.dependencies import build_dependency_graph
    from rtlprep.mcp_data import ReadOnlyRtl
    a=ast(ff(n("List",list=[assign(ref("q",12),ref("src",9)),
                                 assign(ref("q",999),ref("src",1))])))
    g=build_dependency_graph(a,expected_top="top")
    p=tmp_path/"rtl_dependencies.json"
    p.write_text(json.dumps(g))
    api=ReadOnlyRtl(graph_file=p)
    for method in (api.register_flow,api.sequential_candidates):
        r=method("top.g.q")
        assert r["identity_policy"]=="exact_semantic_address"
        assert r["counts"]["unresolved_target_assignments"]==1
        assert r["items"][0]["coverage"]=="partial"
        assert r["items"][0]["paths"]==[]
    del g["register_flow"]["identity_policy"]
    p.write_text(json.dumps(g))
    assert ReadOnlyRtl(graph_file=p).register_flow("top.g.q")["identity_policy"]=="legacy_unverified"


def test_unresolved_target_with_known_writer_stays_partial():
    body=n("List",list=[assign(ref("q",12),ref("src",9)),
                       assign(ref("q",999),ref("src",1))])
    f,q,t=run(ast(ff(body)))
    assert f["counts"]["unresolved_target_assignments"]==1
    assert f["counts"]["partial_processes"]==1
    assert all(r["items"][0]["paths"]==[] for r in (f,q,t))
