"""Independent port-level oracle for fixed-priority OpenTitan arbitration."""
from rtlprep.evidence_catalog import require

WIDTHS = (3, 5, 8)


def lanes(n, seq):
    return sum(((17 * seq + 29 * i) % 256) << (8 * i) for i in range(n))


def fixed_vectors(n):
    rows = [(0, 0, 0)]
    rows.extend((1, req, ready) for ready in (0, 1) for req in range(1 << n))
    return [(rst, req, ready, lanes(n, i)) for i, (rst, req, ready) in enumerate(rows)]


def fixed_choices(vectors, n):
    for _, req, _, _ in vectors:
        yield next((i for i in range(n) if req & (1 << i)), None)


def verify(log, vectors, n, choices=fixed_choices):
    lines = [row.split() for row in log.splitlines() if row.startswith(("ARB ", "ARB_DONE "))]
    require(len(lines) == len(vectors) + 1 and lines[-1] == ["ARB_DONE", str(len(vectors))],
            "arbiter transcript population")
    qualified = blocked = grants = 0
    for cycle, (row, inputs, selected) in enumerate(zip(lines[:-1], vectors, choices(vectors, n), strict=True)):
        require(len(row) == 10 and row[:2] == ["ARB", str(cycle)], "arbiter observation identity")
        rst, req, ready, data, valid, grant, idx, payload = map(lambda value: int(value, 16), row[2:])
        require((rst, req, ready, data) == inputs, "sampled arbiter inputs")
        qualify = selected is not None
        require(valid == qualify and grant == ((1 << selected) if qualify and ready else 0), "grant or validity")
        if qualify:
            require(idx == selected and payload == ((data >> (8 * selected)) & 255), "selected index or payload")
        qualified += qualify
        blocked += qualify and not ready
        grants += bool(grant)
    return {"vectors": len(vectors), "qualified_selections": qualified, "blocked_valid": blocked,
            "grants": grants, "unqualified_payloads": len(vectors) - qualified}


def negative_control(log, vectors, n, choices):
    rows = log.splitlines()
    index = next(i for i, row in enumerate(rows) if row.startswith("ARB "))
    mutated = rows[index].split()
    mutated[7] = f"{int(mutated[7], 16) ^ 1:x}"
    rows[index] = " ".join(mutated)
    try:
        verify("\n".join(rows), vectors, n, choices)
    except ValueError as exc:
        require("grant or validity" in str(exc), "arbiter mutation refused at wrong stage")
        return "incorrect_grant_refused"
    raise ValueError("Arbiter mutation unexpectedly accepted")
