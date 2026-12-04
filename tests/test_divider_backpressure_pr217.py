import pytest

from scripts.oracle_divider_backpressure_pr217 import parse_edges, replay


def test_log_parser_rejects_misattributed_samples():
    vector = "VECTOR 0 0 00000013 c0000000 30"
    edge = "EDGE 0 0 0 1 1 0 0 00000013 00000000 00000000"
    assert parse_edges(f"{vector}\n{edge}") == [
        {"vector": [0, 19, 3 << 30, 30], "rows": [[0, 0, 1, 1, 0, 0, 19, 0, 0]]}
    ]
    with pytest.raises(AssertionError):
        parse_edges(f"{vector}\n{edge.replace('EDGE 0', 'EDGE 1')}")


def test_replay_rejects_missing_packet():
    with pytest.raises(ValueError):
        replay("")
