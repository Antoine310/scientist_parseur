"""Join decoded DIV identity, EX acceptance and physical writes to integer x3."""
from scripts.oracle_core_divider_backpressure_pr218 import verify as verify_bus

SCOPE = "bounded_whole_core_divider_register_provenance"
DIV_ID = [0x110, 0x0220C1B3, 3]


def parse_registers(log):
    bus, issued, writes, edges = [], [], [], []
    for line in log.splitlines():
        if line.startswith("CPU_DIV_ID "):
            _, cycle, pc, word, rd = line.split()
            issued.append([int(cycle), int(pc, 16), int(word, 16), int(rd)])
        elif line.startswith("CPU_DIV_RF "):
            _, cycle, wea, aa, da, web, ab, db, valid, ready, before, after = line.split()
            writes.append([int(cycle), int(wea), int(aa), int(da, 16), int(web), int(ab), int(db, 16),
                           int(valid), int(ready), int(before, 16), int(after, 16)])
        else:
            bus.append(line)
            if line.startswith("CPU_STATE "):
                edges.append(int(line.split()[1]))
    return bus, issued, writes, edges


def verify(log, name, words, stalled):
    bus, issued, writes, edges = parse_registers(log)
    evidence = verify_bus("\n".join(bus), name, words, stalled)
    packet = evidence["divider_packet"]
    start, transfer = packet["start_cycle"], packet["transfer_cycle"]
    divide_id, = [row for row in issued if row[1] == DIV_ID[0]]
    assert divide_id == [start - 1, *DIV_ID]
    store_id = next(row for row in issued if row[0] > divide_id[0])
    assert store_id[1:3] == [0x114, words[5]]
    assert transfer <= store_id[0] < evidence["signature_store_grant"]
    assert store_id[0] - transfer <= 1
    assert [row[0] for row in writes] == sorted(set(edges)) == edges
    assert [row[0] for row in issued] == sorted({row[0] for row in issued})
    assert {row[0] for row in issued} <= set(edges)
    samples = {row[0]: row for row in evidence["samples"]}
    expected = 0
    before_transfer = []
    for cycle, wea, aa, da, web, ab, db, valid, ready, before, after in writes:
        assert {wea, web, valid, ready} <= {0, 1} and 0 <= aa < 64 and 0 <= ab < 64
        assert before == expected
        if wea and aa == 3:
            expected = da
        if web and ab == 3:
            expected = db
        assert after == expected
        if cycle in samples:
            assert (web, ab, db) == (1, 3, samples[cycle][7])
            assert (valid, ready) == (int(cycle == transfer),) * 2
            if cycle < transfer:
                before_transfer.append(cycle)
        else:
            assert not (web and ab == 3)
        assert not (wea and aa == 3)
    assert before_transfer == list(range(start, transfer))
    assert expected == packet["result"] == 19 // 3
    first_change = next(cycle for cycle, *_, before, after in writes if before != after)
    first_result = next(cycle for cycle, *_, after in writes if after == packet["result"])
    assert first_change < first_result <= transfer
    assert first_result == transfer - packet["backpressure_cycles"]
    return {**evidence, "id_samples": issued, "register_samples": writes, "divide_id_cycle": divide_id[0],
            "first_x3_change_cycle": first_change, "first_x3_result_cycle": first_result,
            "x3_port_b_writes_before_transfer": len(before_transfer)}
