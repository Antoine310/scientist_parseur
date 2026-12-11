"""Reconstruct witness queues from the real AXI-Stream port traffic."""
from collections import deque

from scripts.oracle_controller_formal_pr199 import witness_values

TOP = "axis_register_formal_pr247"
BAD_TOP = "axis_register_bad_oracle_pr247"
FIELDS = ("data", "keep", "last", "id", "dest", "user")
CONTROL = ("clk", "rst", "src_valid", "src_ready", "sink_valid", "sink_ready")
GOALS = {"full_with_distinct_beats", "drained_after_full", "exchange_at_one"}


def replay(trace, *, bad_oracle=False):
    path = (BAD_TOP, "test") if bad_oracle else (TOP,)
    keys = (*CONTROL, *(f"{side}_{field}" for side in ("src", "sink") for field in FIELDS))
    rows = witness_values(trace, path, keys)
    queue = deque()
    goals = set()
    stalled_src = stalled_sink = None
    initialized = was_full = corrupted_beat_seen = False
    edges = 0
    for sample, following in zip(rows, rows[1:]):
        if sample["clk"] or not following["clk"]:
            continue
        edges += 1
        if sample["rst"]:
            initialized = True
            queue.clear()
            stalled_src = stalled_sink = None
            was_full = False
            continue
        assert initialized
        src = tuple(sample["src_" + key] for key in FIELDS)
        sink = tuple(sample["sink_" + key] for key in FIELDS)
        accept = sample["src_valid"] and sample["src_ready"]
        emit = sample["sink_valid"] and sample["sink_ready"]
        if stalled_src is not None:
            assert sample["src_valid"] and src == stalled_src
        if stalled_sink is not None:
            assert sample["sink_valid"] and sink == stalled_sink
        assert bool(queue) == bool(sample["sink_valid"])
        if queue:
            assert sink == queue[0]
            altered = (*queue[0][:-1], queue[0][-1] ^ 1)
            corrupted_beat_seen |= sink != altered
        if len(queue) == 2:
            was_full = True
            if not sample["sink_ready"] and queue[0] != queue[1]:
                goals.add("full_with_distinct_beats")
        if was_full and not queue:
            goals.add("drained_after_full")
        if accept and emit and len(queue) == 1 and src != sink:
            goals.add("exchange_at_one")
        if emit:
            queue.popleft()
        if accept:
            queue.append(src)
        assert len(queue) <= 2
        stalled_src = src if sample["src_valid"] and not sample["src_ready"] else None
        stalled_sink = sink if sample["sink_valid"] and not sample["sink_ready"] else None
    assert edges and initialized
    if bad_oracle:
        assert corrupted_beat_seen
    else:
        assert goals <= GOALS
    return {"rising_edges": edges, "goals": sorted(goals),
            "bad_oracle_detectable": bad_oracle and corrupted_beat_seen}
