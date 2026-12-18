import pytest
from scripts.graph_inventory import declarations, inventory


def test_inventory_does_not_execute_or_infer_support():
    data = b'raise RuntimeError()\nclass EdgeKind:\n    A = "a"\nclass Edge:\n    src: str\n'
    assert declarations(data) == {"EdgeKind": {"a": 3}, "Edge": {"src": 5}}
    with pytest.raises(ValueError):
        declarations(b'class NodeKind:\n A="a"\n B="a"')


def test_pin_before_parse(tmp_path):
    p = tmp_path/"src/hdl_kgraph"
    p.mkdir(parents=True)
    (p/"schema.py").write_text("!")
    with pytest.raises(ValueError, match="drift"):
        inventory(tmp_path)


def test_multiedges_and_foreign_endpoint():
    from scripts.export_graph_panel import validate
    from scripts.parent_panel import manifest

    kg = dict(nodes=[["a", dict(kind="signal")]], edges=[], errors={})
    meta = dict(source_fingerprint="x", top="fabric")
    row = dict(files=manifest(0), kgraph=kg,
               rtlprep=dict(index=meta, graph=dict(meta, nodes=["q"], edges=[])))
    edge = dict(confidence=0.8, kind="reads")
    kg["edges"] = [["a", "a", i, edge] for i in (0, 1)]
    assert validate(row, 0)["relations"]["reads"] == 2
    with pytest.raises(ValueError, match="profile"):
        validate(row, 1)
    for extra in [["a", "a", 0, edge], ["a", "b", 2, edge]]:
        kg["edges"][1] = extra
        with pytest.raises(ValueError, match="edge identity"):
            validate(row, 0)


def test_sites_are_not_parent_counts():
    from scripts.compare_graph_facts import reference, diff
    syntax = reference(0, False)
    active = reference(0, True)
    assert len(syntax["sites"]) == 12 and len(active["sites"]) == 11
    assert len(syntax["ports"]) == 16 and len(active["ports"]) == 14
    assert diff(active["sites"], syntax["sites"])["missing"] == [("selector", "chosen", "marker")]
    assert diff(syntax["sites"], reference(1, True)["sites"])["added"] == [
        ("selector", "pass", "bypass")]


def test_wrong_direction_and_duplicate_identity():
    from scripts.compare_graph_facts import diff, kg, rtl
    rows = [dict(module="m", path="m", parent=None, ports=[dict(name="d", direction="Out")])]
    data, _ = rtl(dict(instances=rows))
    mismatch = diff(data["ports"], {("m", "d", "input")})
    assert mismatch == dict(common=[], added=[("m", "d", "output")], missing=[("m", "d", "input")])
    with pytest.raises(ValueError):
        rtl(dict(instances=rows*2))
    with pytest.raises(ValueError):
        kg(dict(nodes=[(k, dict(kind="module", name="m")) for k in ("a", "b")], edges=[]))


def test_selection_join_fails_closed():
    from scripts.graph_bindings import bind_selectors
    pos = dict(file="f", line=3)
    edge = dict(kind="port_output", location=pos, target="u.q")
    sel = dict(source=pos, signal="u.q", context="u", role="write",
               selection=dict(kind="bit", index=0))
    assert bind_selectors([edge], [sel]) == {("f", 3, "u.q"): 0}
    for edges, selections in [([], [sel]), ([edge]*2, [sel]), ([edge], [sel]*2),
                              ([edge], [dict(sel, context="v")]),
                              ([edge], [dict(sel, selection=dict(kind="bit", index=True))])]:
        with pytest.raises(ValueError):
            bind_selectors(edges, selections)


def test_wrong_lane_remains_visible():
    from scripts.graph_bindings import expected, diff
    ref = expected(1, True)
    assert len(ref) == 22 and len(expected(1, False)) == 24
    row = ("fabric", "a", "pair_lane", "q", "q[0]")
    wrong = (*row[:-1], "q[1]")
    result = diff((ref-{row}) | {wrong}, ref)
    assert result["added"] == [wrong] and result["missing"] == [row]


def test_cross_module_port_rejected():
    from scripts.graph_bindings import external
    graph = dict(nodes=[("a", dict(kind="instance", name="u", qualified_name="top.u",
                                   attrs=dict(target="other"))),
                        ("b", dict(kind="port", name="q", qualified_name="leaf.q"))],
                 edges=[("a", "b", 0, dict(kind="connects", attrs={}))])
    with pytest.raises(ValueError, match="foreign"):
        external(graph)


def test_static_map_refuses_dynamic_defaults_and_overloads():
    from scripts.map_hdlx_graph import functions
    doc = b'raise Exception()\ndef search(name, depth=4): pass\n'
    assert functions(doc, {"search"})["search"]["defaults"] == {"depth": 4}
    for invalid in [doc+doc, b"def search(depth=compute()): pass", b"pass"]:
        with pytest.raises(ValueError):
            functions(invalid, {"search"})


def test_data_edge_alone_cannot_decide_operator():
    from scripts.graph_matrix import expression_kind
    signal = dict(kind="signal", path="m.d")
    invert = dict(kind="unary", operand=signal, operator="BitwiseNot")
    xor = dict(kind="binary", left=signal, operator="BinaryXor", right=dict(
        kind="conversion", operand=dict(kind="constant_reference", name="FLIP")))
    assert [expression_kind(e, "m") for e in (signal, invert, xor)] == ["identity", "invert", "xor_flip"]
    for change in (dict(xor, operator="BinaryOr"), dict(invert, operator="LogicalNot"),
                   dict(signal, path="foreign.d")):
        with pytest.raises(ValueError):
            expression_kind(change, "m")
