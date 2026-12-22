from copy import deepcopy

import pytest

from scripts.h19_headers import controls
from scripts.h21_controls import block_status, classify


def example():
    parent = dict(kind="AlwaysComb", slot=0, at=[0, 1, 3])
    expected = ["always_comb", [0, 1, 3], [[[0, 2, 5], "else"], [[0, 4, 7], "item1"]]]
    frames = {i: dict(family=family, status="verified", header=dict(span=[at]))
              for i, (family, at) in enumerate([("process", [0, 1, 3]), ("conditional", [0, 2, 5]),
                                                 ("case", [0, 4, 7])])}
    frames[2]["labels"] = {"item0": {}, "item1": {}}
    return [dict(slot=3, status="physical"), parent, expected,
            [3, "path", [[0, "process"], [1, "else"], [2, "item1"]]], frames]


def test_two_independent_paths_and_missing_premises():
    args = example()
    assert classify(*args) == ("guarded", None)
    for fault in ("wrong_owner", "arm", "label", "order", "location", "missing", "partial", "reference"):
        row, parent, oracle, reply, frames = deepcopy(args)
        if fault == "wrong_owner":
            parent["slot"] = 4
        elif fault == "arm":
            reply[2][1][1] = "then"
        elif fault == "label":
            reply[2][2][1] = "item0"
        elif fault == "order":
            reply[2][1:] = reply[2][1:][::-1]
        elif fault == "location":
            frames[1]["header"]["span"][0][2] += 1
        elif fault == "missing":
            reply[2].pop()
        elif fault == "partial":
            frames[2]["status"] = "unresolved"
        else:
            oracle = None
        with pytest.raises(ValueError):
            classify(row, parent, oracle, reply, frames)


def test_empty_is_not_complete_and_process_only_is_not_guarded():
    row, parent, oracle, reply, frames = example()
    reply[2] = reply[2][:1]
    oracle[2] = []
    assert classify(row, parent, oracle, reply, frames) == ("process_only", None)
    assert block_status([]) == "empty"
    assert block_status(["guarded", "process_only"]) == "all_paths"
    for missing in ("partial", "expanded", "refused", "unconfirmed", "unresolved"):
        assert block_status(["guarded", missing]) == "incomplete"


def test_nonphysical_and_unresolved_are_never_promoted():
    row, parent, oracle, reply, frames = example()
    unknown = ["unresolved", None, []]
    assert classify(row, parent, unknown, reply, frames)[0] == "unconfirmed"
    frames[1].update(status="unresolved", reason="missing")
    reply[1] = "partial"
    assert classify(row, parent, oracle, reply, frames) == ("partial", "missing")
    row.update(status="refused", reason="compound")
    with pytest.raises(ValueError, match="nonphysical"):
        classify(row, parent, None, reply, frames)
    assert classify(row, parent, None, [3, "refused", "compound"], frames) == ("refused", "compound")


def test_labels_are_compared_to_physical_bytes():
    raw = {0: [b"case (s)\n", b"  1: x=a;\n"]}
    h = dict(span=[[0, 1, 1], [0, 1, 8]], last=")", text="case (s)")
    label = dict(span=[[0, 2, 3], [0, 2, 4]], last=":", text="1:")
    frame = dict(header=h, labels={"item0": label})
    assert controls(frame, raw) == {(0, 1), (0, 2)}
    label["text"] = "0:"
    with pytest.raises(ValueError, match="changed RTL header"):
        controls(frame, raw)
