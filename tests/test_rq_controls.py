from types import SimpleNamespace
import pytest

from rtlprep.rq_controls import Unsupported, guard_slot, member_bit


def test_repeated_guard_slot_and_branch():
    obj = {"guards": [dict(kind="if", branch="then", expression={"kind": "signal"})]}
    assert guard_slot(obj, 0, "ifTrue") == {"kind": "signal"}
    assert guard_slot(None, 0, "ifTrue") is None
    for slot, arm in [(-1, "ifTrue"), (1, "ifTrue"), (0, "ifFalse"), (0, "unknown")]:
        with pytest.raises(ValueError):
            guard_slot(obj, slot, arm)


def test_serialized_member_is_scoped_and_unambiguous():
    raw = "3 pkg::cfg"
    decl = dict(kind="Parameter", type=raw, name="P", value="1'b1")
    ast = dict(body=dict(members=[decl]))
    node = dict(kind="MemberAccess", member="2 flag", type="bit", constant="1'b1",
                value=dict(kind="NamedValue", type=raw, symbol="1 P", constant="1'b1"))
    alias = dict(kind="TypeAlias", target="struct packed{bit flag;}pkg::s$1")
    types = SimpleNamespace(types={raw: alias}, truncated=False)
    obs = ({(raw, "flag"): {"2"}}, {"2": {(raw, "flag")}})

    def bind(instance=""):
        return member_bit(ast, node, instance, {"1": ["/body/members/0"]}, types, obs)

    assert bind()["value"] == "1"
    with pytest.raises(Unsupported):
        bind("/other")
    obs[0][(raw, "flag")].add("4")
    with pytest.raises(Unsupported):
        bind()
    obs[0][(raw, "flag")].remove("4")
    node["constant"] = "1'bx"
    with pytest.raises(Unsupported):
        bind()
