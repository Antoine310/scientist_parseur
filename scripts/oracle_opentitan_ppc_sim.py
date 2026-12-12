"""Reference a rotating selection by its next scan position."""
from scripts.oracle_opentitan_arbiter_sim import WIDTHS, lanes


def vectors(n):
    high, full = 1 << (n - 1), (1 << n) - 1
    rows = [(0, 0, 0), (1, 0, 0), (1, high, 0), (1, high | 1, 0), (1, high | 1, 1)]
    rows.extend((1, full, 1) for _ in range(n + 2))
    remaining = full ^ 2
    for bit in (*range(2, n), 0):
        rows.append((1, remaining, 1))
        remaining -= 1 << bit
    rows.extend(((1, 0, 1), (1, high, 0), (0, high | 1, 0),
                 (1, high | 1, 1), (1, high, 1), (1, 0, 1)))
    return [(rst, req, ready, lanes(n, seq)) for seq, (rst, req, ready) in enumerate(rows)]


def choices(vectors, n):
    cursor = 0
    for reset_n, req, ready, _ in vectors:
        if not reset_n:
            cursor = 0
        order = ((cursor + offset) % n for offset in range(n))
        winner = next((index for index in order if req & (1 << index)), None)
        yield winner
        if reset_n and winner is not None:
            cursor = (winner + ready) % n


def profiles():
    return [(f"ppc-n{n}", n, True, vectors(n), choices) for n in WIDTHS]
