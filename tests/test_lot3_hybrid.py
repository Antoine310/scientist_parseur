from copy import deepcopy

import pytest

from rtlprep.hybrid_source import NOTICE, render_patch, supplement
from scripts.lot3_audit import decode


def sample():
    ids = dict(configuration_id="c", population_sha256="p")
    physical = dict(instance="a", family="assignment", status="physical", operator="<=",
                    lhs=["d"], rhs=["q"], span=[[0, 1, 1], [0, 1, 6]])
    # Same file and slot in another instance. It has its own identity.
    other = dict(physical, instance="b", slot=1, span=[[0, 2, 1], [0, 2, 6]])
    fact = dict(physical, slot=1)
    decision = dict(status="local_paths", target="d", writes={"1": dict(rhs=["q"], span=other["span"])})
    port = dict(parent="a", instance="b", port="out", direction="Out", slot=5,
                readers=[["a", 1]], writers=[["third", 12]])
    doc = dict(schema="signal_context_v3", configuration_id="c", files={"0": "X"},
               facts={"a": {"1": fact}, "b": {}}, decisions={"b": {"1": decision}}, items=[port])
    shared = dict(physical, span=[[0, 3, 1], [0, 4, 2]])
    refusal = dict(family="assignment", instance="b", status="refused")
    rows = [fact, other, dict(shared, slot=2), dict(shared, slot=3),
            dict(refusal, slot=4, reason="compound"), dict(refusal, slot=6, reason="no_syntax")]
    adapters = [dict(instance="b", slot=4, status="body_residual", role="body", reason="compound"),
                dict(instance="b", slot=6, status="output_adapter", role="actual", reason="no_syntax",
                     port="out", direction="Out", connection=5)]
    words = [dict(instance="b", slot=4, status="exact", previous="compound",
                  words=[[[0, 5, 1], "n"], [[0, 5, 3], "+="], [[0, 5, 6], "1"]])]
    return (doc, dict(ids, schema="native_delivery_v1", items=deepcopy(rows)),
            dict(ids, schema="native_refused_assignments_v1", items=adapters),
            dict(ids, schema="native_written_operands_v1", items=words),
            {0: ["d <= q;", "d <= q;", "d <=", " q;", "n += 1;"]})


def test_generate_and_multiline_preserve_multiplicity_and_refusals():
    args = sample()
    copy = deepcopy(args)
    patch = supplement(*args)
    assert args == copy
    assert patch["external"] == [("third", 12)]
    assert [b["columns"] for b in patch["blocks"]] == [[1, 2], [1, 6]]
    text = render_patch(patch)
    assert "3 2,3 d <=\n4 +  q;" in text
    assert "5 4!compound n += 1;" in text
    assert "d <= q;" not in text
    links, spans, used, external = decode(text.removeprefix(NOTICE+"\n"), {"X": args[-1][0]})
    assert links == {("b", 6): 5} and external == 1
    assert spans == {("a", 2): (["X", 3, 4], None), ("a", 3): (["X", 3, 4], None),
                     ("b", 4): (["X", 5, 5], "compound")}
    assert used == {("X", 3), ("X", 4), ("X", 5)}
    args[1]["items"].reverse()
    assert render_patch(supplement(*args)) == text


def test_adapter_outside_parent_is_not_a_source_assignment():
    args = sample()
    args[0]["items"] = []
    patch = supplement(*args)
    assert patch["adapters"] == {"b": [(6, None)]}
    assert "ADAPT b 6:-" in render_patch(patch)


@pytest.mark.parametrize("kind", ["population", "configuration", "duplicate", "dangling", "fact",
                                  "target", "operator", "missing", "partial", "role", "port", "overlap",
                                  "origin", "bounds", "expanded"])
def test_fail_closed(kind):
    doc, delivery, adapters, lexical, sources = sample()
    rows = delivery["items"]
    if kind == "population":
        lexical["population_sha256"] = "alien"
    elif kind == "configuration":
        doc["configuration_id"] = "other"
    elif kind == "duplicate":
        rows.append(rows[2])
    elif kind == "dangling":
        doc["items"][0]["writers"] = [["a", 3]]
    elif kind == "fact":
        rows[0]["rhs"] = ["x"]
    elif kind == "target":
        rows[1]["lhs"] = ["d", "[", "i", "]"]
    elif kind == "operator":
        rows[1]["operator"] = "="
    elif kind == "missing":
        lexical["items"].clear()
    elif kind == "partial":
        lexical["items"][0]["status"] = "individual_tokens"
    elif kind == "role":
        adapters["items"][-1]["role"] = "body"
    elif kind == "port":
        doc["items"][0]["port"] = "foreign"
    elif kind == "overlap":
        rows[3]["span"] = [[0, 4, 2], [0, 4, 3]]
    elif kind == "origin":
        rows[2]["span"] = [[0, 3, 1], [1, 4, 2]]
    elif kind == "bounds":
        rows[2]["span"] = [[0, 3, 1], [0, 6, 2]]
    elif kind == "expanded":
        rows[2]["status"] = "expanded"
    with pytest.raises(ValueError):
        supplement(doc, delivery, adapters, lexical, sources)


@pytest.mark.parametrize("before,after", [
    ("n += 1;", "n = 1;"), ("2,3", "2,2"), ("4 +", "4 2"), ("3 2,3", "3 +"),
    ("ADAPT b 6:5", "ADAPT b 6:5 6:7"), ("SOURCE a X", "SOURCE a Y"),
    ("4 +  q;", "4 +  q;\n4 +  q;"),
])
def test_decode_rejects_tampering(before, after):
    args = sample()
    text = render_patch(supplement(*args)).removeprefix(NOTICE+"\n")
    assert before in text
    with pytest.raises(ValueError):
        decode(text.replace(before, after), {"X": args[-1][0]})
