"""Read formal witnesses for the three exact register-file elaborations."""
from scripts.oracle_controller_formal_pr199 import witness_values

TOP = "register_file_formal_pr220"
PROBE = "register_file_probe_pr220"
MODES = ("prove", "cover", "bmc")
PROFILES = ((0, 0), (1, 0), (1, 1))
COVERS = {"integer_collision_b_wins", "f0_is_writable_only_with_distinct_fp_bank", "x0_ignores_both_ports"}
MUTANT = "a_over_b_disagrees_on_collision"


def expected_step(before, addr, fpu_bank, prior, *, a_wins=False):
    if addr == 0 or (addr >= 32 and not fpu_bank):
        return 0
    candidates = {port: before["d" + port] for port in ("a", "b")
                  if before["we_" + port] and before["w" + port] == addr}
    first, second = ("a", "b") if a_wins else ("b", "a")
    return candidates.get(first, candidates.get(second, prior))


def witness(trace, mutant=False):
    scope = (TOP + "_mutant", "check_mutant") if mutant else (TOP,)
    pins = ("clk", "rst_n", "scan", "ra", "rb", "rc", "we_a", "we_b", "wa", "wb", "da", "db")
    rows = witness_values(trace, scope, (*pins, "reads"))
    assert rows == witness_values(trace, (*scope, "dut"), (*pins, "reads"))
    official_inputs = ("clk", "rst_n", "scan_cg_en_i", "raddr_a_i", "raddr_b_i", "raddr_c_i",
                       "we_a_i", "we_b_i", "waddr_a_i", "waddr_b_i", "wdata_a_i", "wdata_b_i")
    official_outputs = ("rdata_a_o", "rdata_b_o", "rdata_c_o")
    mask = (1 << 32) - 1
    for profile in range(len(PROFILES)):
        official = witness_values(trace, (*scope, "dut", f"profiles<{profile}>", "rf"),
                                  (*official_inputs, *official_outputs))
        assert len(official) == len(rows)
        for row, rtl in zip(rows, official):
            assert all(row[pin] == rtl[net] for pin, net in zip(pins, official_inputs))
            assert all(rtl[net] == ((row["reads"] >> (32 * (profile * 3 + port))) & mask)
                       for port, net in enumerate(official_outputs))
    assert not rows[0]["rst_n"]
    hits = set()
    for before, after in zip(rows, rows[1:]):
        assert all(before[k] == after[k] for k in ("ra", "rb", "rc"))
        if before["rst_n"] != after["rst_n"]:
            assert before["clk"] == after["clk"]
        if not after["rst_n"]:
            assert after["reads"] == 0
        if not (after["rst_n"] and before["rst_n"] and after["clk"] and not before["clk"]):
            continue
        for profile in range(len(PROFILES)):
            for port, label in enumerate(("ra", "rb", "rc")):
                addr = before[label]
                offset = 32 * (profile * 3 + port)
                prior, current = ((row["reads"] >> offset) & mask for row in (before, after))
                assert current == expected_step(before, addr, profile == 1, prior)
                collision = before["we_a"] and before["we_b"] and addr == before["wa"] == before["wb"]
                if mutant and current != expected_step(before, addr, profile == 1, prior, a_wins=True):
                    assert collision and before["da"] != before["db"]
                    hits.add(MUTANT)
                if mutant or port != 2 or profile != 0:
                    continue
                if collision and 0 < addr < 32 and before["da"] != before["db"]:
                    hits.add("integer_collision_b_wins")
                if addr == 32 and before["we_b"] and before["wb"] == 32 and before["db"]:
                    assert (after["reads"] >> 160) & mask == before["db"]
                    assert current == (after["reads"] >> 256) & mask == 0
                    hits.add("f0_is_writable_only_with_distinct_fp_bank")
                if collision and addr == 0 and before["da"] and before["db"]:
                    assert current == 0
                    hits.add("x0_ignores_both_ports")
    label, = hits
    return label


def replay(log):
    """Reconstruct all profile and read-port values from a two-port scoreboard."""
    state = [{}, {}, {}]
    phases = [(address, phase) for address in range(64) for phase in range(5)]
    phases.extend((address, 5) for address in range(64))
    cursor, resets = 0, []
    done = False
    for line in log.splitlines():
        if line.startswith("RF_RESET "):
            assert not done and int(line.split()[1], 16) == 0
            resets.append(cursor)
            state = [{}, {}, {}]
        elif line.startswith("RF "):
            assert not done and resets
            fields = line.split()[1:]
            phase, scan, ra, rb, rc, we_a, wa, we_b, wb = map(int, fields[:9])
            da, db, before, after = (int(field, 16) for field in fields[9:])
            assert (ra, phase) == phases[cursor]
            assert scan == ra % 2 and (rb, rc) == (ra ^ 32, (ra + 1) % 64)
            assert (we_a, we_b) == ((1, 0), (0, 1), (1, 1), (1, 1), (0, 0), (0, 0))[phase]
            assert (wa, wb) == (ra, rb if phase == 3 else ra)
            assert (da, db) == (0x01230000 | wa, 0x89AB0000 | wa)
            before_expected = [bank.get(addr, 0) for bank in state for addr in (ra, rb, rc)]
            assert before == sum(value << (32 * i) for i, value in enumerate(before_expected))
            for profile, bank in enumerate(state):
                for enabled, addr, value in ((we_a, wa, da), (we_b, wb, db)):
                    if enabled and addr and (addr < 32 or profile == 1):
                        bank[addr] = value
            after_expected = [bank.get(addr, 0) for bank in state for addr in (ra, rb, rc)]
            assert after == sum(value << (32 * i) for i, value in enumerate(after_expected))
            cursor += 1
        elif line == "RF_DONE":
            assert not done and cursor == len(phases)
            done = True
    assert done and resets == [0, 320]
    return {"sampled_edges": cursor, "reset_events": len(resets), "read_checks_per_edge": 18,
            "total_read_checks": cursor * 18}
