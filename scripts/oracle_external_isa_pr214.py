"""Reconcile external ISA traces with archived RTL bus and ID observations."""
from scripts.oracle_core_boot_pr203 import BOOT


def parse_trace(log, words, *, trapped_instructions=None):
    trap_codes = {0x73: 12} if trapped_instructions is None else trapped_instructions
    instructions, transactions = [], []
    for line in log.splitlines():
        event, *fields = line.split()
        if event == "REF_STEP":
            pc, word, next_pc, trap = (int(field, 16) for field in fields)
            index, offset = divmod(pc - BOOT, 4)
            assert not offset and 0 <= index < len(words) and words[index] == word
            assert not instructions or instructions[-1][2] == pc
            assert trap == 0 or trap_codes.get(word) == trap
            instructions.append([pc, word, next_pc, trap])
        elif event in ("REF_LOAD", "REF_STORE"):
            addr, width, value = int(fields[0], 16), int(fields[1]), int(fields[2], 16)
            assert width in (1, 2, 4) and addr % width == 0 and 0 <= addr < BOOT
            assert 0 <= value < 1 << (width * 8)
            transactions.append(["load" if event == "REF_LOAD" else "store", addr, width, value])
        else:
            raise ValueError(f"unrecognized ISA trace record: {event}")
    assert instructions and instructions[0][0] == BOOT
    assert instructions[-1][1] == 0x6F and instructions[-1][0] == instructions[-1][2]
    return instructions, transactions


def reconcile(log, words, rtl_cases, id_cases):
    instructions, operations = parse_trace(log, words)
    bus = []
    for operation, address, width, value in operations:
        lane = address % 4
        mask = ((1 << width) - 1) << lane
        bus.append([operation, address, value << (8 * lane), mask])
    signature = [row[1:] for row in bus if row[0] == "store"]
    for report in rtl_cases:
        assert report["store_signature"] == signature
        if "data_transactions" in report:
            rtl = []
            for operation, address, value, mask in report["data_transactions"]:
                active = sum(0xFF << (8 * i) for i in range(4) if mask & (1 << i))
                rtl.append([operation, address, value & active, mask])
            assert rtl == bus
    completed = [(pc, word) for pc, word, _, trap in instructions if not trap]
    for report in id_cases:
        admitted = [(pc, word) for _, pc, word in report["admitted"]]
        assert admitted[:len(completed)] == completed
        assert all(row == completed[-1] for row in admitted[len(completed):])
    return {"external_steps": instructions, "external_memory": operations, "store_signature": signature,
            "rtl_bus_profiles": len(rtl_cases), "rtl_id_profiles": len(id_cases)}
