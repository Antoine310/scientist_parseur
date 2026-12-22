import pytest

from scripts.port_factor import sample


@pytest.mark.parametrize("n", [2, 8, 32, 128])
def test_controlled_difference(n):
    left, right = (sample(n, flag)["records"] for flag in (True, False))
    assert len({r["signal"] for r in right}) == n
    for a, b in zip(left, right, strict=True):
        assert a["signal"] == "s000"
        assert len(b["signal"]) == len(a["signal"])
        assert dict(b, signal="s000") == a


def test_lexical_selection():
    from scripts.paired_ports import select

    files = {"a": "ab a$ foo_a", "b": "// a", "c": "leaf a();"}
    assert select(files, [["top.a", "port"]]) == {"b": "// a", "c": "leaf a();"}


def test_paired_messages():
    from scripts.paired_ports import GUIDES, prepare, request

    targets = [["top.u", "p000"]]
    contexts, _, _ = prepare({"a": "u"}, sample(2, True), targets)
    assert set(contexts) == set(GUIDES) == {"R0", "R1", "R2", "R3", "R4"}
    messages = [request(targets, k, v) for k, v in contexts.items()]
    assert len({m.splitlines()[0] for m in messages}) == 1
    assert messages[0] == messages[1]
    with pytest.raises(ValueError):
        prepare({}, sample(2, True), targets*2)


@pytest.mark.parametrize("answer,label", [
    ('[["q","a",1]]', "correct"), ('[["q","b",1]]', "wrong_citation"),
    ('[["q[0]","a",1]]', "wrong_expression"), ('[null]', "abstained"),
    ('[["q","a",true]]', "invalid"), ('[["q","a",1.0]]', "invalid"),
    ('[]', "invalid"), ('null', "invalid"), ('bad', "invalid"),
])
def test_scoring(answer, label):
    from scripts.score_ports import score

    assert score(answer, [["q", "a", 1]]) == [label]


def test_cpu_anchor():
    from scripts.paired_cpu import anchors

    targets = [["t.u", "port"]]
    anchors({"f": ".port (sig),"}, targets, [["sig", "f", 1]])
    for text in ("// .port(sig)", ".port(other)", ".port(sig[1])"):
        with pytest.raises(ValueError):
            anchors({"f": text}, targets, [["sig", "f", 1]])


def test_refuse_oracle_drift():
    from scripts.paired_ports import receipt

    class Bytes:
        encode_ordinary = staticmethod(str.encode)

    with pytest.raises(ValueError, match="answer drift"):
        receipt(Bytes(), {"a": "u"}, sample(2, True), [["top.u", "p000"]],
                [["other", "fixture.sv", 1]])
