"""Independent literal path oracles and negative scope identity tests."""
import json
import pytest
from rtlprep.analysis import summarize_ast
from rtlprep.index import build_index, get_instance_tree
from rtlprep.instance_identity import instance_catalog, instance_path
from rtlprep.symbols import SignalResolver
from rtlprep.dependencies import build_dependency_graph
from rtlprep.aggregate_layout import assignment_sites
from rtlprep.capture_audit import inventory, Budget


def n(kind, **kw):
    return {"kind":kind, **kw}


def var(name,addr):
    return n("Variable", name=name, addr=addr, type="logic")


def ref(name,addr):
    return n("NamedValue", symbol=f"{addr} {name}", type="logic")


def instance(name, members=(), module="leaf"):
    return n("Instance", name=name, body=n("InstanceBody",name=module,members=list(members)))


def gen(name,*members,active=True):
    return n("GenerateBlock", name=name, members=list(members), isUninstantiated=not active)


def root(*members):
    return {"design":n("Root",members=[instance("top",members,"top")])}


def leaf():
    # Same declaration addresses in different instance bodies are intentional:
    # identity includes the qualified owner, never address alone.
    stmt=n("ExpressionStatement",expr=n("Assignment",left=ref("q",12),
           right=ref("d",11),isNonBlocking=True))
    ff=n("ProceduralBlock",procedureKind="AlwaysFF",body=n("Timed",
         timing=n("SignalEvent",edge="PosEdge",expr=ref("clk",10)),stmt=stmt))
    return instance("u",[var("clk",10),var("d",11),var("q",12),ff])


def design():
    return root(gen("g1",leaf()),gen("g2",gen("inner",leaf())),
                gen("off",leaf(),active=False))


def test_qualified_instances_and_lexical_parent():
    a=design(); idx=build_index(a,expected_top="top")
    expected=["top","top.g1.u","top.g2.inner.u"]
    assert [x["hierarchy_path"] for x in summarize_ast(a)["instances"]]==expected
    assert [x["path"] for x in idx["instances"]]==expected
    assert idx["instances"][2]["generate_scopes"]==["g2","inner"]
    assert [x["parent"] for x in get_instance_tree(idx)]==[None,"top","top"]
    assert idx["counts"]["instances"]==3


def test_resolver_and_all_primary_views():
    a=design(); idx=build_index(a,expected_top="top")
    resolver=SignalResolver(a,idx)
    for p in ("top.g1.u","top.g2.inner.u"):
        assert resolver.resolve_exact(p,ref("q",12))==p+".q"
    assert resolver.resolve_exact("top.u",ref("q",12)) is None
    g=build_dependency_graph(a,expected_top="top",index=idx)
    paths=("top.g1.u","top.g2.inner.u")
    expected={p+".q" for p in paths}
    for key in ("expressions","register_flow","sequential_candidates","intercycle_dependencies"):
        assert {x["target"] for x in g[key]["items"]}==expected,key
    # Historical bit-access admission requires a selection or concat.
    assert g["bit_accesses"]["items"]==[]
    assert g["bit_dependency_graph"]["edges"]==[]
    edges={(x["source"],x["target"],x["kind"]) for x in g["edges"]}
    for p,other in zip(paths,reversed(paths)):
        assert (p+".d",p+".q","data") in edges
        assert (p+".clk",p+".q","event") in edges
        assert (other+".d",p+".q","data") not in edges
        assert (other+".clk",p+".q","event") not in edges
    assert {x["instance"] for x in g["register_flow"]["process_inventory"]}==set(paths)
    assert not any("top.u." in x or ".off." in x for x in g["nodes"])


def test_occurrence_censuses_agree():
    a=design()
    expected=["top.g1.u","top.g2.inner.u"]
    sites=list(assignment_sites(a))
    independent=inventory(a,{"top",*expected},Budget())
    assert [x[0] for x in sites]==expected
    assert [x[2] for x in independent]==expected
    assert [id(x[2]) for x in sites]==[id(x[0]) for x in independent]
    assert len({x[1] for x in independent})==2


@pytest.mark.parametrize("label",["","a.b","a/b","[0]","bad name",None])
def test_unproven_scope_fails_closed(label):
    with pytest.raises(ValueError,match="unproven_generate_instance_scope"):
        build_index(root(gen(label,leaf())),expected_top="top")


def test_duplicate_qualified_path_rejected():
    with pytest.raises(ValueError,match="dupliqué"):
        build_index(root(gen("g",leaf(),leaf())),expected_top="top")


def test_inactive_duplicate_does_not_collide():
    idx=build_index(root(gen("g",leaf()),gen("g",leaf(),active=False)),expected_top="top")
    assert [x["path"] for x in idx["instances"]]==["top","top.g.u"]


@pytest.mark.parametrize("kind",["GenerateBlockArray","Scope"])
def test_unproven_container_fails_closed(kind):
    with pytest.raises(ValueError,match="unproven_generate_instance_scope"):
        build_index(root(n(kind,name="g",members=[gen("i",leaf())])),expected_top="top")


def test_unsupported_instance_array_fails_closed():
    with pytest.raises(ValueError,match="unsupported_instance_array_identity"):
        build_index(root(n("InstanceArray",name="g",members=[leaf()])),expected_top="top")


def test_empty_generate_without_instance_retains_parent():
    idx=build_index(root(gen("",var("x",9))),expected_top="top")
    assert idx["counts"]["instances"]==1
    assert idx["signals"]==[]


def test_catalog_parent_mismatch_rejected():
    a=design()
    child=a["design"]["members"][0]["body"]["members"][0]["members"][0]
    with pytest.raises(ValueError,match="instance_identity_owner_disagreement"):
        instance_path(instance_catalog(a),child,"top.g1")


@pytest.mark.parametrize("cap",["MAX_INSTANCE_DEPTH","MAX_INSTANCE_MEMBERS","MAX_INSTANCES"])
def test_catalog_budgets(monkeypatch,cap):
    import rtlprep.instance_identity as identities
    monkeypatch.setattr(identities,cap,1)
    with pytest.raises(ValueError,match="instance_identity_.*budget"):
        instance_catalog(design())


def test_no_address_persisted_in_index():
    result=build_index(design(),expected_top="top")
    assert '"addr"' not in json.dumps(result)


def test_selected_bit_edges_keep_generated_instance_identity():
    a=design()
    for outer in a["design"]["members"][0]["body"]["members"][:2]:
        child=outer["members"][0]
        if child["kind"]=="GenerateBlock":
            child=child["members"][0]
        members=child["body"]["members"]
        members.extend([n("Variable",name="bits",addr=20,type="logic[1:0]"),
                        var("bit_copy",21),
                        n("ContinuousAssign",assignment=n("Assignment",
                          left=ref("bit_copy",21),
                          right=n("ElementSelect",type="logic",
                                  value=n("NamedValue",symbol="20 bits",type="logic[1:0]"),
                                  selector=n("IntegerLiteral",type="int",value="0")),
                          isNonBlocking=False))])
    g=build_dependency_graph(a,expected_top="top")
    assert {x["target"] for x in g["bit_accesses"]["items"]}=={
        "top.g1.u.bit_copy","top.g2.inner.u.bit_copy"}
    assert {(x["source"],x["source_bit"],x["target"],x["target_bit"])
            for x in g["bit_dependency_graph"]["edges"]}=={
        ("top.g1.u.bits",0,"top.g1.u.bit_copy",0),
        ("top.g2.inner.u.bits",0,"top.g2.inner.u.bit_copy",0)}


def test_published_graph_and_api_provenance_parity(tmp_path, monkeypatch):
    from rtlprep import runner
    from rtlprep.manifest import load_design
    from scripts.run_member_benchmark_pr91 import historical_digest
    from scripts.run_member_optimization_pr92 import historical_digest as digest92

    # Real publication code with a synthetic AST; no tool execution claim.
    source=tmp_path/"top.sv"
    source.write_text("module top; endmodule\n")
    manifest=tmp_path/"design.json"
    manifest.write_text(json.dumps({"top":"top","sources":[str(source)],
                                    "include_dirs":[],"defines":[]}))
    a=design()
    out=tmp_path/"out"
    out.mkdir()
    def fake_analyze(d,folder,timeout):
        (folder/"elaborated_ast.json").write_text(json.dumps(a))
        return {"status":"passed"}
    monkeypatch.setattr(runner,"analyze",fake_analyze)
    result=runner.dependency_design(load_design(manifest),out,180)
    assert result["status"]=="passed",result
    idx=json.loads((out/"rtl_index.json").read_text())
    published=json.loads((out/"rtl_dependencies.json").read_text())
    api=json.loads(json.dumps(build_dependency_graph(a,expected_top="top",index=idx)))
    expected="declared_source_bytes_top_include_paths_defines_only"
    for report in (idx,published,api,build_index(a,expected_top="top")):
        assert report["source_fingerprint_scope"]==expected
        assert report["transitive_includes_verified"] is False
    assert published["source_fingerprint"]==idx["source_fingerprint"]
    assert "source_fingerprint" not in api
    # Same contract as #93; no extra exclusions.
    assert {k:v for k,v in published.items() if k!="source_fingerprint"}==api
    assert historical_digest(published)==historical_digest(api)
    assert digest92(published)==digest92(api)
