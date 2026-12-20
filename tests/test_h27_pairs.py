from hashlib import sha256

import pytest

from rtlprep.priority_pairs import factor, pair
from scripts.h27_expand import expand


def pin(text):
    return sha256(text.encode()).hexdigest()


ONE = "Choix\n\ny = (s ? (a ? x : z) : (t ? x : v));\nligne = (s ? 3 : (t ? 8 : 9));\n"


def test_first_match_and_nested_data():
    packed = factor(ONE)
    assert packed.endswith("y=s=>(a ? x : z)@3;t=>x@8;v@9\n")
    assert expand(packed, pin(ONE)) == ONE


def test_identical_values_different_writers():
    text = "test\n\nx = (p ? a : a);\nligne_x = (p ? 15 : 9);\nk = (t ? b : c);\nligne_k = 42;\n"
    packed = factor(text)
    assert packed.endswith("x=p=>a@15;a@9\nk=(t ? b : c)@42\n")
    assert expand(packed, pin(text)) == text


@pytest.mark.parametrize("old,new", [
    ("@3", "@2"), ("@3", "@03"), ("@3", ""), ("x : z", "x : x"),
    ("v@9", "t=>v@9"), ("s=>", "=>"), ("t=>x@8;", ""), ("x@8", "@8"),
    ("s=>(a ? x : z)@3;t=>x@8", "t=>x@8;s=>(a ? x : z)@3"),
    ("Choix", "Autre"), ("@9\n", "@9"), ("@9\n", "@9\ny=v@9\n"),
])
def test_provenance_predicate_and_envelope_corruption(old, new):
    msg = factor(ONE)
    assert old in msg
    with pytest.raises(ValueError):
        expand(msg.replace(old, new), pin(ONE))


@pytest.mark.parametrize("rhs,site", [("a", "0"), ("a", "2'b1"), ("a", "1\n"), ("a@z", "3"),
                                        ("a;z", "3"), ("(t ? b : a)", "(q ? 2 : 3)"),
                                        ("(a ? x : y)", "(a ? (b ? 1 : 2) : 3)"),
                                        ("(s ? x)", "(s ? 2 : 3)")])
def test_reject_outside_grammar(rhs, site):
    with pytest.raises(ValueError):
        pair("z", rhs, site)


def test_refusals_do_not_become_equations():
    text = "test\n\nRepli RTL, règle indisponible.\nL23 casez (s)\n"
    assert expand(factor(text), pin(text)) == text
    with pytest.raises(ValueError):
        expand(text[:-2]+"X\n", pin(text))


def test_reader_does_not_accept_an_unmarked_fallback():
    with pytest.raises(ValueError, match="fallback"):
        expand(ONE, pin(ONE))


def test_unpaired_outputs_and_duplicate_names():
    for message in (ONE.replace("ligne =", "ligne_x ="), ONE+ONE.split("\n", 1)[1][1:],
                    ONE.replace("ligne = ", ""), ONE.rstrip()):
        with pytest.raises(ValueError):
            factor(message)


def test_all_public_variants_against_original_reader(tmp_path):
    pytest.importorskip("pyslang")
    from rtlprep.extended_priority import FixedRead
    from scripts.h20_check import isolated
    from scripts.h20_comparison import contexts, question
    from scripts.h20_trials import BODIES, source

    seen = []
    for family in BODIES:
        for flip in (0, 1):
            text = source(family, flip)
            row, _ = isolated(tmp_path, text, "trial", "trial.sv", compiler=FixedRead)["items"]
            original = question() + contexts(text, row)["R"] + "\n"
            compact = factor(original)
            assert expand(compact, pin(original)) == original
            assert (original == compact) == (family == "wild")
            seen.append(pin(compact))
    assert len(set(seen)) == 8
