import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.completeness_structure import binding


def bind(decl, **updates):
    ctx = "t.u", "t", {"x": decl}, {1: 1, 2: 0}, {1: 1}, {id(decl): "declaration"}
    return binding({"port": dict(decl), **updates}, "/site", ctx, None, {}, {})


PORT = dict(name="x", kind="Port", addr=1, direction="In", type="logic")


def test_open_requires_unique_matching_declaration():
    assert bind(PORT)["binding"] == "no_serialized_expression"
    for patch in ({"direction": "Out"}, {"type": "bit"}, {"name": "y"}, {"addr": 2}):
        with pytest.raises(Unsupported):
            bind(PORT, **{"port": {**PORT, **patch}})
    with pytest.raises(Unsupported):
        bind({**PORT, "direction": "InOut"})
    with pytest.raises(Unsupported):
        bind(PORT, expr=None)


def test_refuse_constant_disagreement_and_fake_output():
    expr = dict(kind="Conversion", type="logic", constant="1'b0",
                operand=dict(kind="IntegerLiteral", type="bit", value="1'b1"))
    with pytest.raises(Unsupported, match="disagreement"):
        bind(PORT, expr=expr)
    with pytest.raises(Unsupported, match="output_adapter"):
        bind({**PORT, "direction": "Out"}, expr=expr)


def test_reject_inactive_and_duplicate_scope_names():
    from rtlprep.active_hierarchy import hierarchy

    def block(name, inactive=False):
        return dict(kind="GenerateBlock", name=name, isUninstantiated=inactive, members=[])

    blocks = [block("same"), block("same"), block("dead", True), block("ok")]
    top = dict(kind="Instance", name="t", body=dict(members=blocks))
    scopes, _ = hierarchy({"design": {"members": [top]}}, {id(top): ("t", None, ())},
                          {id(b): i for i, b in enumerate(blocks)})
    assert scopes == {3: {"path": "t.ok", "owner": "t", "branch": None}}


def test_constant_tag_without_lexical_identity_is_insufficient():
    expr = dict(kind="ElementSelect", type="logic",
                selector=dict(kind="NamedValue", type="integer", constant="0", symbol="77 k"))
    with pytest.raises(Unsupported, match="unverified_iteration_selector"):
        bind(PORT, expr=expr)


def test_nested_instance_arrays_are_not_flattened():
    from rtlprep.array_identities import resolve_array
    node = {"name": "a", "range": "[2:1]", "members": [{"kind": "InstanceArray"} for _ in range(2)]}
    with pytest.raises(Unsupported, match="unresolved_array_element"):
        resolve_array(node, "top", {"a": 1}, {}, {})
