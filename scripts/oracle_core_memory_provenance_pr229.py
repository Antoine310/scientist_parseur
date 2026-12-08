"""Join aligned memory instructions to actual EX/LSU grants and ordered responses."""
from collections import deque
from typing import NamedTuple

from scripts.oracle_core_branch_load_pr226 import DELAYS as LOAD_DELAYS, PROGRAMS as LOAD_PROGRAMS, verify as verify_load
from scripts.oracle_core_branch_store_pr227 import DELAYS as STORE_DELAYS, PROGRAMS as STORE_PROGRAMS, verify as verify_store

SCOPE = "bounded_aligned_whole_core_memory_provenance"
PROGRAMS = LOAD_PROGRAMS | STORE_PROGRAMS
DELAYS = LOAD_DELAYS | STORE_DELAYS


class Sample(NamedTuple):
    cycle: int
    pc: int
    active: int
    write: int
    size: int
    misaligned: int
    misaligned_ex: int
    ex_valid: int
    ex_ready: int
    outstanding: int
    trans_valid: int
    trans_ready: int
    bus: int
    address: int
    lanes: int
    write_data: int
    read_data: int


def parse(log):
    bus, samples = [], []
    for line in log.splitlines():
        if line.startswith("CPU_MEM_EX "):
            _, cycle, pc, *fields = line.split()
            samples.append(Sample(int(cycle), int(pc, 16), *map(int, fields[:-4]),
                                  *[int(field, 16) for field in fields[-4:]]))
        else:
            bus.append(line)
    return bus, samples


def provenance(samples, admissions):
    """Consume admissions and OBI responses in order, even when grant and response share an edge."""
    instructions = {c + 1: (c, pc, word) for c, pc, word, *_ in admissions if word & 127 in (0x03, 0x23)}
    pending = deque()
    accepted = []
    active = None
    waited = 0
    for s in samples:
        req, grant, response = (bool(s.bus & bit) for bit in (4, 2, 1))
        assert 0 <= s.bus <= 7 and len(pending) == s.outstanding
        assert bool(s.trans_valid and s.trans_ready) == bool(req and grant)
        if response:
            assert pending
            previous = pending.popleft()
            assert previous["grant_cycle"] < s.cycle
            previous["response_cycle"] = s.cycle
            if previous["kind"] == "load":
                previous["value"] = s.read_data
        if s.cycle in instructions:
            assert active is None
            active = instructions.pop(s.cycle)
            waited = 0
        assert bool(s.active) == (active is not None)
        if active is None:
            assert not req
            continue
        id_cycle, pc, word = active
        assert s.pc == pc and not (s.misaligned or s.misaligned_ex or s.size)
        assert s.write == (word & 127 == 0x23) and (word >> 12) & 7 == 2
        assert bool(s.ex_valid and s.ex_ready) == bool(req and grant)
        if not (req and grant):
            waited += 1
            continue
        assert s.address % 4 == 0 and s.lanes == 15
        record = {"id_cycle": id_cycle, "pc": pc, "word": word, "first_ex_cycle": id_cycle + 1,
                  "grant_cycle": s.cycle, "held_ex_edges": waited,
                  "kind": "store" if s.write else "load", "address": s.address, "lanes": s.lanes}
        if s.write:
            record["value"] = s.write_data
        pending.append(record)
        accepted.append(record)
        active = None
    assert not pending and not instructions and active is None
    return accepted


def verify(log, name, words, stalled):
    bus, samples = parse(log)
    parent = verify_store if name in STORE_PROGRAMS else verify_load
    evidence = parent("\n".join(bus), name, words, stalled)
    edges = [int(line.split()[1]) for line in bus if line.startswith("CPU_STATE ")]
    done, = [int(line.split()[1]) for line in bus if line.startswith("CPU_DONE ")]
    assert [s.cycle for s in samples] == edges + [done]
    assert not (samples[-1].active or samples[-1].bus & 5 or samples[-1].outstanding)
    records = provenance(samples, evidence["operand_samples"])
    assert [[r["kind"], r["address"], r["value"], r["lanes"]] for r in records] == evidence["data_transactions"]
    assert [r["grant_cycle"] for r in records] == [int(line.split()[1]) for line in bus
                                                   if line.startswith(("CPU_STORE ", "CPU_LOAD "))]
    assert [r["response_cycle"] for r in records] == [int(line.split()[1]) for line in bus
                                                      if line.startswith("CPU_DATA_RESPONSE ")]
    return {**evidence, "memory_records": records, "ex_samples": [list(s) for s in samples]}
