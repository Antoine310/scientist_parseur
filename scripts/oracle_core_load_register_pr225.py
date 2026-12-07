"""Join physical writes of x3 to the load response and later ID admissions."""
from scripts.oracle_core_boot_pr203 import BOOT
from scripts.oracle_core_divider_register_pr219 import parse_registers
from scripts.oracle_core_load_waw_pr224 import DELAYS, PROGRAMS, verify as verify_waw

SCOPE = "bounded_whole_core_load_register_write_provenance"


def verify(log, name, words, stalled):
    bus, issued, writes, edges = parse_registers(log)
    evidence = verify_waw("\n".join(bus), name, words, stalled)
    assert [row[0] for row in writes] == sorted(set(edges)) == edges
    assert [row[:3] for row in issued] == [row[:3] for row in evidence["operand_samples"]]
    response = evidence["load_response_cycle"]
    delay = DELAYS[name]
    load_grant = response - delay
    expected = 0
    port_a, port_b = [], []
    consumer, = [r for r in evidence["operand_samples"] if r[1] == BOOT + 24]
    for cycle, wea, aa, da, web, ab, db, valid, ready, before, after in writes:
        assert {wea, web, valid, ready} <= {0, 1} and 0 <= aa < 64 and 0 <= ab < 64
        assert before == expected
        if wea and aa == 3:
            port_a.append([cycle, da, before, after, valid, ready])
            expected = da
        if web and ab == 3:
            port_b.append([cycle, db])
            expected = db
        assert after == expected
        if cycle == consumer[0]:
            assert consumer[5] == before
    assert [r[:2] for r in port_a] == [[c, 0] for c in range(load_grant + 1, response)] + [[response, 19]]
    assert [r[2:4] for r in port_a] == ([[3, 0]] + [[0, 0]] * (delay - 2) + [[0, 19]]
                                        if delay > 1 else [[3, 19]])
    assert all(r[4:] == [0, 0] for r in port_a[:-1])
    assert port_b[0][1] == 3 and port_b[0][0] <= load_grant
    if "_same_" in name:
        assert port_b[1:] == [[evidence["writer_admission_cycle"] + 1, 7]] and expected == 7
    else:
        assert len(port_b) == 1 and expected == 19
    assert not ({r[0] for r in port_a} & {r[0] for r in port_b})
    return {**evidence, "register_samples": writes, "port_a_x3_writes": port_a, "port_b_x3_writes": port_b,
            "port_a_x3_writes_before_load_response": len(port_a) - 1}
