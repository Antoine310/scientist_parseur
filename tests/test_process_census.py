import pytest

from scripts.check_process_census import validate


@pytest.mark.parametrize("lines", [[153], [153, 155, 155], [153, 154]])
def test_manual_reference_detects_site_mutations(lines):
    def process(owner, start, writes):
        return {"source": {"line": start}, "owner": owner,
                "events": [{"edge": "PosEdge"}, {"edge": "NegEdge"}],
                "writes": [{"source": {"line": n}, "lhs": "NamedValue", "nba": True} for n in writes]}

    children = [process(i, 15, [17, 19]) for i in (0, 1)]
    validate("prim_count", children + [process(2, 151, [153, 155])])
    with pytest.raises(AssertionError):
        validate("prim_count", children + [process(2, 151, lines)])
