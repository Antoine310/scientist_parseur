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


def test_order_requires_signed_descending_stop_and_exact_iterator():
    from rtlprep.static_loops import Unsupported as LoopError
    from rtlprep.rq_loop_order import iterator_values

    def literal(x):
        return dict(kind="IntegerLiteral", type="int", value=str(x))

    decl = dict(kind="Variable", type="int", lifetime="Automatic", addr=7, name="i", initializer=literal(3))
    var = dict(kind="NamedValue", type="int", symbol="7 i")
    step = dict(kind="UnaryOp", op="Postdecrement", operand=var)
    stop = dict(kind="BinaryOp", op="GreaterThanEqual", left=var, right=literal(0))
    loop = dict(initializers=[], steps=[step], stopExpr=stop)
    assert iterator_values(loop, decl, {}) == [3, 2, 1, 0]
    for changed in [dict(stopExpr=dict(stop, right=dict(literal(0), type="int unsigned"))),
                    dict(steps=[dict(step, operand=dict(var, symbol="8 i"))]),
                    dict(steps=[dict(step, op="Postincrement")]), dict(steps=[step, step])]:
        with pytest.raises(LoopError):
            iterator_values(dict(loop, **changed), decl, {})
    with pytest.raises(LoopError):
        iterator_values(loop, dict(decl, initializer=literal(100)), {})
    step["op"] = "Postincrement"
    stop.update(op="LessThan", right=literal(6))
    assert iterator_values(loop, decl, {}) == [3, 4, 5]


def test_lexical_context_uses_segments_and_excludes_self():
    from rtlprep.rq_unchecked import context
    anchors = {"/m/1": ("a", "case"), "/m/10": ("b", "process"), "/m/10/x": ("c", "assignment")}
    assert context("/m/10/x/right/operand", anchors) == dict(id="c", family="assignment", field="right")
    assert context("/m/10/x", anchors) == dict(id="b", family="process", field="x")
    assert context("/m/11/x", anchors) is None
