import pytest

from scripts.oracle_writer_nba_flush_pr201 import BOOT, EXPECTED, controls
from scripts.run_writer_nba_flush_pr201 import observe


def transcript():
    lines = []
    for i, (_, labels, mask, _, result, ingress) in enumerate(EXPECTED):
        lines.append(f"FLUSH_NBA_BEGIN {i}")
        lines.extend("FSM_EDGE " + " ".join(map(str, edge)) for edge in BOOT + ingress)
        lines.append(f"FLUSH_NBA {i} 1 9 {result} {result} {labels} {mask}")
    return lines


def test_trajectory_boundaries_keep_each_front_with_its_trial():
    rows = observe("\n".join(transcript()))["samples"]
    assert [len(row["ingress"]) for row in rows] == [5, 5, *([6] * 9)]
    assert [row["pre_q"] for row in rows] == [9] * len(EXPECTED)
    with pytest.raises(AssertionError):
        observe("\n".join(transcript()[1:]))
    with pytest.raises(AssertionError):
        observe("\n".join(transcript()[:-1]))


def test_reads_keep_latched_data_and_fetch_error_distinct():
    assert [name for name, value in controls(0, 1).items() if value] == ["data_err_q"]
    assert [name for name, value in controls(0, 2).items() if value] == ["is_fetch_failed_i"]
    assert [name for name, value in controls(64, 8).items() if value] == ["wfi_i", "debug_req_pending"]
