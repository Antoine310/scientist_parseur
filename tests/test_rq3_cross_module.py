from copy import deepcopy
from io import BytesIO
from zipfile import ZipFile

import pytest

from scripts.rq3_cross_module import context, lexical, select, siblings, summary
from scripts.rq3_token_table import tokens, table


def test_sibling_symbol_and_direction():
    first = dict(direction="Out", instance="t.a", parent="t", slot=1,
                 source=["t.a", 0], sink=["t", 2], writers=[1, 3], readers=[], status="writer_only")
    last = dict(direction="In", instance="t.b", parent="t", slot=1,
                source=["t", 2], sink=["t.b", 0], writers=[], readers=[8], status="reader_only")
    ids = dict(configuration_id="c", population_sha256="p")
    graph = dict(**ids, items={})
    ports = dict(**ids, items=[first, last])
    assert list(siblings(ports, graph)) == [(first, last)]
    for key, value in (("readers", []), ("source", ["t", 4]), ("instance", "t.a")):
        changed = deepcopy(ports)
        changed["items"][1][key] = value
        if key == "instance":
            changed["items"][1].update(sink=["t.a", 0], slot=2)
        assert not list(siblings(changed, graph))
    with pytest.raises(ValueError):
        list(siblings(ports, dict(graph, configuration_id="wrong")))


def test_select_complete_spans():
    pair = [dict(instance="a", slot=0, direction="Out", parent="t", writers=[1, 2]),
            dict(instance="b", slot=0, direction="In", parent="t", readers=[3])]
    ports = {(r["instance"], 0): dict(r, signal="t.net", port="p", source=[0, i, 1])
             for i, r in enumerate(pair, 1)}
    writes = {(name, i): dict(status="physical", family="assignment", span=[[i, 1, 1], [i, 2, 1]])
              for i, name in enumerate("aab", 1)}
    assert select(pair, ports, writes)[1] == ((0, 1), (0, 2), (1, 1), (1, 2),
                                              (2, 1), (2, 2), (3, 1), (3, 2))
    ports["b", 0]["signal"] = "other"
    with pytest.raises(ValueError):
        select(pair, ports, writes)


def test_lexical_and_pairing():
    files = {0: ["p", "p2", "p$", "p_x", ".p(x)"]}
    assert lexical(files, ["p"], 0) == {(0, 1), (0, 5)}
    assert lexical(files, ["p"], 2) == {(0, n) for n in range(1, 6)}
    with pytest.raises(ValueError):
        context(files, ["a"], {(0, 0)})
    samples = [dict(missing=dict(raw=n), tokens=dict(raw=c, rtlprep=5))
               for n, c in ((1, 100), (0, 2), (0, 5), (0, 6))]
    assert summary(samples, "raw") == dict(complete=3, incomplete=1, baseline=13, rtlprep=15,
                                           saved=-2, wins=1, ties=1, losses=1)


def test_totals_do_not_charge_reasoning_twice():
    row = dict(input_tokens=42, output_tokens=15, reasoning_tokens=10, arm="A")
    assert tokens(row) == (42, 15, 57)
    assert tokens(dict(row, reasoning_tokens=None)) == (42, 15, 57)
    with pytest.raises(ValueError):
        tokens(dict(row, reasoning_tokens=16))
    buf = BytesIO()
    with ZipFile(buf, "w") as z:
        z.writestr("manifest.json", '{"simulated":true}')
    with pytest.raises(ValueError):
        list(table(buf))
