import pytest

from rtlprep.rq_enrichment import obstacles


def test_nested_causes_and_refusal():
    src = {"kind": "Conversion", "operand": {"kind": "NamedValue"}}
    view = {"kind": "conversion", "operand": {"kind": "signal"}}
    assert list(obstacles(src, view, lambda _: None, "/a")) == [
        ("/a", "Conversion"), ("/a/operand", "reference")]
    assert list(obstacles(src, view, lambda _: "top.q", "/a")) == [("/a", "Conversion")]
    assert list(obstacles(src, {"kind": "unsupported"}, None, "/a")) == [("/a", "unsupported")]


def test_no_silent_zip():
    with pytest.raises(ValueError):
        list(obstacles({"kind": "Concatenation", "operands": [{}]}, {"operands": []}, None, ""))


def test_conversion_types_are_distinct():
    from rtlprep.rq_enrichment import conversion, type_record
    assert conversion({"type": "logic[9:4]", "operand": {"type": "int"}}) == {
        "source": dict(raw="int", width=32, bounds=[31, 0], signed=True, four_state=False),
        "destination": dict(raw="logic[9:4]", width=6, bounds=[9, 4], signed=False, four_state=True)}
    for raw in (None, "bit[0:7]", "opaque", "x"*129):
        assert "refusal" in type_record(raw)
    assert type_record("integer")["four_state"] is True


def test_binary_maps_against_arithmetic():
    from rtlprep.rq_enrichment import binary_origins, type_record

    def mapping(a, b):
        return binary_origins(dict(source=type_record(a), destination=type_record(b)))

    for a, b, mod, sign in [
        ("logic signed[3:0]", "logic signed[5:0]", 64, True),
        ("bit[3:0]", "logic[5:0]", 64, False),
        ("logic[3:0]", "logic[1:0]", 4, False),
    ]:
        positions = mapping(a, b)["lsb_first"]
        for x in range(16):
            y = sum(((x >> i) & 1) << j for j, i in enumerate(positions) if i is not None)
            assert y == (x-16 if sign and x >= 8 else x) % mod
    assert "refusal" in mapping("int", "logic[63:0]")
    assert "refusal" in mapping("opaque", "int")
    assert "refusal" in binary_origins(dict(source=dict(type_record("int"), signed=False)))


@pytest.mark.parametrize("ascending", [True, False])
@pytest.mark.parametrize("mode", ["Simple", "IndexedUp", "IndexedDown"])
def test_range_modes(ascending, mode):
    from rtlprep.rq_enrichment import selection

    def literal(x):
        return dict(kind="IntegerLiteral", value=str(x), type="int")

    x, y = {"Simple": (2, 5) if ascending else (5, 2), "IndexedUp": (2, 4), "IndexedDown": (5, 4)}[mode]
    node = dict(selectionKind=mode, value={"type": "logic[0:7]" if ascending else "logic[7:0]"},
                left=literal(x), right=literal(y), type="logic[3:0]")
    assert selection(node, {})["indices_lsb_first"] == ([5, 4, 3, 2] if ascending else [2, 3, 4, 5])
    assert "refusal" in selection(dict(node, left=literal(12)), {})
    assert "refusal" in selection(dict(node, type="logic[4:0]"), {})
    assert "refusal" in selection(dict(node, left=dict(kind="NamedValue", constant="2")), {})


def test_parameter_is_lexically_bound():
    from rtlprep.rq_enrichment import parameter
    decl = dict(kind="Parameter", addr=42, name="i", value="1", type="integer", isLocal=True)
    ref = dict(symbol="42 i", type="integer", constant="1", kind="NamedValue")
    scope = [decl, {"rhs": ref}]
    ast = {"body": {"members": [{"members": [dict(decl, addr=41)]}, {"members": scope}]}}
    path = "/body/members/1/members/1/rhs"
    assert parameter(ast, "", path)["declaration"] == "/body/members/1/members/0"
    for mutation in [dict(symbol="41 i"), dict(symbol="42 j"), dict(type="int"), dict(constant="2")]:
        scope[1]["rhs"] = dict(ref, **mutation)
        assert "refusal" in parameter(ast, "", path)
    scope[1]["rhs"] = ref
    scope.append(decl)
    assert "refusal" in parameter(ast, "", path)


def test_process_without_unique_anchor_is_rejected():
    from rtlprep.rq_premises import contexts
    with pytest.raises(ValueError, match="ambiguous process"):
        contexts({}, {}, {"signals": []}, None, {}, [{"target": "t.x", "declaration": {"file": "x"}}])
