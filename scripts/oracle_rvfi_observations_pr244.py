"""Reconcile the upstream RVFI monitor's individual fields with independent traces."""
import re

from scripts.oracle_core_illegal_pr240 import PROGRAMS, verify as verify_core
from scripts.oracle_rvfi_compatibility_pr243 import inventory

SCOPE = "official_rvfi_monitor_directed_observations"


def unbound_reads(interface, wrapper):
    body = re.sub(r"//[^\n]*", "", interface).split("\n);", 1)[1]
    return [pin for pin in inventory(interface, wrapper)["unbound_inputs"]
            if re.search(r"\b" + re.escape(pin) + r"\b", body)]


def bench_source(source, monitor):
    assert source.count("    cv32e40p_core #(") == source.count("endmodule") == 1
    source = source.replace("    cv32e40p_core #(", "    cv32e40p_tb_wrapper #(")
    lines = source.splitlines(keepends=True)
    ports = [line for line in lines if line.lstrip().startswith((".apu_gnt_i(", ".apu_busy_o("))]
    assert len(ports) == 2
    bench = "".join(line for line in lines if line not in ports).replace("dut.", "dut.cv32e40p_top_i.core_i.")
    return bench.replace("endmodule", monitor + "endmodule")


def verify(log, name, words, stalled, isa):
    assert words == PROGRAMS[name]
    rows, bus = [], []
    for line in log.splitlines():
        if line.startswith("RVFI "):
            _, cycle, order, pc, word, npc, trap, stop, rd, *values = line.split()
            rows.append([int(cycle), int(order), *map(lambda s: int(s, 16), (pc, word, npc)),
                         *map(int, (trap, stop, rd)), *[int(v, 16) for v in values]])
        else:
            bus.append(line)
    rtl = verify_core("\n".join(bus), name, words, stalled)
    assert [r[1] for r in rows] == list(range(1, len(rows) + 1))
    assert [r[0] for r in rows] == sorted({r[0] for r in rows})
    steps = isa["steps"]
    expected = [[pc, word, int(bool(trap))] for pc, word, _, trap in steps]
    sequence = [[r[2], r[3], r[5]] for r in rows]
    assert sequence[:len(expected)] == expected and all(r == expected[-1] for r in sequence[len(expected):])
    fields = []
    for row, record in zip([r for r in rows if r[10] or r[11]], rtl["memory_records"], strict=True):
        cycle, _, pc, word, _, _, _, rd, result, address, rmask, wmask, rdata, wdata = row
        assert (pc, word, address) == (record["pc"], record["word"], record["address"])
        assert cycle == record["response_cycle"] + 1
        expected_mask = [0xFFFFFFFF, 0] if record["kind"] == "load" else [0, 0xFFFFFFFF]
        observed_mask = [rmask, wmask]
        assert observed_mask == expected_mask[::-1]
        if record["kind"] == "load":
            assert rd == (word >> 7) & 31 and result == record["value"]
        fields.append({"pc": pc, "cycle": cycle, "expected_masks": expected_mask, "observed_masks": observed_mask,
                       "memory_data": [rdata, wdata]})
    assert all(r[4] == 0 and r[6] == 0 for r in rows)
    return {"ordered_rows": rows, "memory_field_observations": fields,
            "next_pc_all_zero": True, "stop_cycle_all_zero": True, "verified_rtl": rtl}
