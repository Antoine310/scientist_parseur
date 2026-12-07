"""Independent arithmetic and handoff contracts for the directed divider packets."""
from scripts.oracle_controller_formal_pr199 import witness_values

FORMAL_TOP = "divider_backpressure_formal_pr217"
VECTORS = ((0, 19, 0), (1, -19, 1), (2, 19, 7), (3, -19, 9))


def parse_edges(log):
    packets = []
    for line in log.splitlines():
        if line.startswith("VECTOR "):
            _, index, op, a, b, shift = line.split()
            assert int(index) == len(packets)
            packets.append({"vector": [int(op), int(a, 16), int(b, 16), int(shift)], "rows": []})
        elif line.startswith("EDGE "):
            fields = line.split()[1:]
            assert len(fields) == 10 and int(fields[0]) == len(packets) - 1
            packets[-1]["rows"].append([*(int(x) for x in fields[1:7]), *(int(x, 16) for x in fields[7:])])
    return packets


def replay(log):
    packets = parse_edges(log)
    cycle = 0
    cases = []
    for packet, (op, a, waits) in zip(packets, VECTORS, strict=True):
        assert packet["vector"] == [op, a & 0xFFFFFFFF, 3 << 30, 30]
        q = abs(a) // 3
        q = -q if a < 0 else q
        expected = (a - 3 * q if op & 2 else q) & 0xFFFFFFFF
        rows = packet["rows"]
        assert [x[0] for x in rows] == list(range(cycle, cycle + len(rows)))
        cycle += len(rows)
        phases = [tuple(x[1:6]) for x in rows]
        assert phases == ([(0, 1, 1, 0, 0)] + [(1, 1, 0, 0, 0)] * 30 + [(1, 2, 0, 0, 0)]
                          + [(2, 2, 0, 1, 0)] * waits + [(2, 0, 0, 1, 1)])
        finish = rows[-(waits + 1):]
        assert all(row[7] == expected for row in finish)
        assert all(row[8] == expected for row in finish[:-1])
        assert [row[6] for row in finish[:-1]] == [0x51C0FFEE ^ (i << 12) for i in range(waits)]
        cases.append({"op": op, "dividend": a, "divisor": 3, "held_cycles": waits,
                      "transfer_cycle": rows[-1][0], "result": expected})
    return {"cases": cases, "sampled_edges": cycle, "held_cycles": sum(r["held_cycles"] for r in cases)}


def formal_witness(trace, mutant=False):
    names = ("clk", "rst_n", "state", "valid", "ready", "a", "result")
    scope = (FORMAL_TOP + "_mutant", "check_mutant") if mutant else (FORMAL_TOP,)
    rows = witness_values(trace, scope, (*names, "checked_valid") if mutant else names)
    probe = witness_values(trace, (*scope, "dut"), names)
    assert [{name: row[name] for name in names} for row in rows] == probe
    kinds = set()
    for before, after in zip(rows, rows[1:]):
        if not (before["rst_n"] and after["rst_n"] and not before["clk"] and after["clk"] and before["state"] == 2):
            continue
        if before["ready"] and after["state"] == 0:
            kinds.add("transfer_to_idle")
        if not before["ready"] and after["state"] == 2 and after["valid"] and before["result"] == after["result"]:
            if mutant and not after["checked_valid"]:
                kinds.add("mutant_drops_valid")
            elif not mutant and before["result"] and before["a"] != after["a"]:
                kinds.add("hold_nonzero_result_while_input_changes")
    expected = {"mutant_drops_valid"} if mutant else {"transfer_to_idle", "hold_nonzero_result_while_input_changes"}
    matched, = kinds & expected
    return matched
