import pytest

from rtlprep.vector_transitions import predict_word, word


@pytest.mark.parametrize("value", [None, -1, 4, True, "x"])
def test_invalid_two_bit_inputs(value):
    with pytest.raises(ValueError, match="invalid_word"):
        word(value, 2)


def test_no_implicit_hold_or_admission():
    record = {"target": "q", "width": 2, "status": "conditional_word_model",
              "paths": [{"write": None, "guards": []}]}
    population = {"items": [record], "scalar_signals": []}
    assert predict_word(population, "q", {"q": 2}) == {"post": 2, "writer": None}
    record["paths"] *= 2
    with pytest.raises(ValueError, match="ambiguous"):
        predict_word(population, "q", {"q": 2})
    record["status"] = "refused"
    with pytest.raises(ValueError, match="unavailable"):
        predict_word(population, "q", {"q": 2})


def test_reset_binding_refuses_ambiguous_missing_or_changed_values():
    from rtlprep.vector_transitions import parameter_source

    rhs = dict(symbol="7 R", type="logic[1:0]")
    decl = dict(kind="Parameter", type=rhs["type"], name="R", addr=7, isPort=True, isLocal=False,
                isBody=False, value="2'b11", initializer={"type": rhs["type"], "constant": "2'b11"})
    def resolve(members):
        return parameter_source(rhs, members, {id(decl): "site"}, (1, 0, False, True))

    assert resolve([decl]) == {"constant": 3, "parameter_id": "site"}
    for members in ([], [decl, decl.copy()], [dict(decl, addr=9)], [decl.copy()]):
        with pytest.raises(ValueError):
            resolve(members)
    decl["initializer"]["constant"] = "2'b01"
    with pytest.raises(ValueError, match="mismatch"):
        resolve([decl])


def test_word_guard_inverts_only_direct_scalar():
    from rtlprep.vector_transitions import word_guard
    expr = {"kind": "unary", "operator": "BitwiseNot", "operand": {"kind": "signal", "path": "rst"}}
    for b in (0, 1):
        assert word_guard(expr, {"rst": b}, {"rst"}) == 1-b
    with pytest.raises(ValueError, match="scalar_inversion"):
        word_guard(expr, {"rst": 1}, set())
    with pytest.raises(ValueError):
        word_guard(expr, {"rst": None}, {"rst"})
