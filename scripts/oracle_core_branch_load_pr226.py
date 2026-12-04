"""Join branch selection, wrong-path fetch and the physical destination of a load."""
from scripts.oracle_core_boot_pr203 import BOOT, verify_transcript
from scripts.oracle_core_divider_consumer_pr221 import parse_operands
from scripts.oracle_core_divider_register_pr219 import parse_registers
from scripts.oracle_core_id_events_pr212 import decode_inputs
from scripts.oracle_core_load_consumer_pr222 import PREFIX, CONSUMER, SIGNATURE
from scripts.oracle_core_memory_pr204 import interpret

SCOPE = "bounded_whole_core_branch_redirect_outstanding_load"
PROGRAMS = {}
DELAYS = {}
for direction, branch in (("taken", 0x00000463), ("fallthrough", 0x00001463)):
    for delay, latency in (("next", 1), ("delayed", 32)):
        name = f"branch_load_{direction}_{delay}"
        PROGRAMS[name] = (*PREFIX, branch, 0x00700193, CONSUMER, SIGNATURE, 0x6F)
        DELAYS[name] = latency


def verify(log, name, words, stalled):
    if words != PROGRAMS[name]:
        raise ValueError(f"unrecognized firmware for {name}")
    return verify_branch(log, words, stalled, DELAYS[name])


def verify_branch(log, words, stalled, delay, *, has_side_store=False):
    lines, operands = parse_operands(log)
    lines, issued, writes, edges = parse_registers("\n".join(lines))
    events, bus = [], []
    for line in lines:
        if line.startswith("CPU_ID_EVENT "):
            _, c, pc, word, status, result = line.split()
            events.append([int(c), *[int(v, 16) for v in (pc, word, status, result)]])
        else:
            bus.append(line)
    operations, branches = interpret(words)
    branch, = branches
    taken = branch["taken"]
    evidence = verify_transcript("\n".join(bus), words, stalled, load_response_delay=delay,
                                 data_transactions=operations,
                                 expect_data_wait=stalled or (has_side_store and delay > 1 and not taken))
    assert [r[0] for r in writes] == [r[0] for r in events] == sorted(set(edges)) == edges
    assert [r[:3] for r in issued] == [r[:3] for r in operands]
    expected_admitted = [[c, pc, word] for c, pc, word, status, _ in events
                         if decode_inputs(status)[:2] == (1, 1)]
    assert expected_admitted == [r[:3] for r in issued]
    assert all(not any(decode_inputs(status)[2:5]) for _, _, _, status, _ in events
               if decode_inputs(status)[:2] == (1, 1))
    branch_cycle, = [c for c, pc, word, _, result in events if result & 2 and pc == branch["source_pc"] and word == words[5]]
    assert [c for c, _, _, _, result in events if result & 1] == ([branch_cycle + 1] if taken else [])
    following = [r for r in issued if r[0] > branch_cycle]
    assert following[0][1] == branch["next_pc"]
    skipped_pc = BOOT + 24
    fetches = [[int(c), int(pc, 16), int(word, 16)] for _, c, pc, word in
               (line.split() for line in bus if line.startswith("CPU_IF_RESPONSE ")) if int(pc, 16) == skipped_pc]
    assert fetches and all(r[2] == words[6] for r in fetches)
    skipped_admissions = [r for r in following if r[1] == skipped_pc]
    a3 = [r for r in writes if r[1:3] == [1, 3]]
    b3 = [r for r in writes if r[4:6] == [1, 3]]
    response, = [int(line.split()[1]) for line in bus if line.startswith("CPU_LOAD_RESPONSE ")]
    assert a3[-1][0] == response and a3[-1][-1] == 19
    assert (branch_cycle < response) == (not stalled)
    if taken or has_side_store:
        assert len(b3) == 1 and b3[-1][-1] == 3
        assert len(skipped_admissions) == int(not taken)
    else:
        admission, = skipped_admissions
        assert len(b3) == 2 and b3[-1][0] == admission[0] + 1 and b3[-1][-1] == 7
        assert response <= admission[0]
    consumer, = [r for r in operands if r[1] == BOOT + 28]
    assert consumer[0] >= response and consumer[11] == (19 if taken or has_side_store else 7)
    if not has_side_store:
        assert consumer[0] > response
    return {**evidence, "branch_id_cycle": branch_cycle, "branch_reference": branch,
            "next_id_cycle": following[0][0], "load_response_cycle": response,
            "fallthrough_fetches": fetches, "fallthrough_admissions": skipped_admissions,
            "operand_samples": operands, "id_events": events, "register_samples": writes}
