"""Reconcile buffered bytes and WB data for asymmetric responses of split loads."""
from scripts.oracle_core_boot_pr203 import BOOT
from scripts.oracle_core_split_half_pr232 import PROGRAMS as HALF, reference as half_reference
from scripts.oracle_core_split_word_pr231 import PROGRAMS as WORD, reference as word_reference, verify_footprint

SCOPE = "bounded_whole_core_asymmetric_split_load_responses"
IMAGES = {"word": WORD["word_offset_3"], "half": HALF["half_negative_3"]}
LATENCY = {"first": (8, 1), "second": (1, 8)}
PROGRAMS = {f"split_{kind}_{phase}": words for kind, words in IMAGES.items() for phase in LATENCY}


def assembled_value(first, second, width, extend, *, offset=3):
    """Reassemble a load from two little-endian response words."""
    bytes_in_order = first.to_bytes(4, "little") + second.to_bytes(4, "little")
    return int.from_bytes(bytes_in_order[offset:offset + width], "little", signed=extend) & 0xFFFFFFFF


def verify(log, name, words, stalled):
    if words != PROGRAMS[name]:
        raise ValueError(f"unrecognized firmware for {name}")
    _, kind, phase = name.split("_")
    width = 4 if kind == "word" else 2
    request_count = 2 if width == 4 else 3
    mask_size = int(width == 2)
    scopes = tuple((index, 2 + i * 2) for i, index in enumerate(range(6, 6 + request_count)))
    latencies = [*LATENCY[phase]] * (request_count - 1) + [1, 1]
    operations = word_reference(3) if kind == "word" else half_reference(3, 0x80E5)
    bus, samples = [], {}
    for line in log.splitlines():
        if line.startswith("CPU_MEM_DATA "):
            _, cycle, buffered, lsu, size, offset, sign, we, rd, value = line.split()
            cycle = int(cycle)
            assert cycle not in samples
            samples[cycle] = [int(buffered, 16), int(lsu, 16), *map(int, (size, offset, sign, we, rd)), int(value, 16)]
        else:
            bus.append(line)
    evidence = verify_footprint("\n".join(bus), words, stalled, 3, operations, scopes, 2, memory_size=mask_size,
                                load_response_delays=latencies, expect_data_wait=True)
    assert list(samples) == [row[0] for row in evidence["ex_samples"]]
    loads = []
    for access in evidence["split_accesses"][1:]:
        first, second = access["beats"]
        extend = width == 2 and access["word"] >> 12 & 7 == 1
        sign_control = int(extend or width == 4)
        expected = assembled_value(first["data"], second["data"], width, extend)
        rd = (access["word"] >> 7) & 31
        first_cycle, final_cycle = first["response_cycle"], second["response_cycle"]
        first_state = samples[first_cycle]
        final_state = samples[final_cycle]
        assert all(samples[c][0] == first["data"] for c in range(first_cycle + 1, final_cycle + 1))
        assert final_state == [first["data"], expected, mask_size, 3, sign_control, 1, rd, expected]
        assert first_state[4:7] == [sign_control, 1, rd]
        assert access["pc"] == BOOT + 28 + (4 if rd == 6 else 0)
        loads.append({"pc": access["pc"], "word": access["word"], "rd": rd, "first_response": first_cycle,
                      "final_response": final_cycle, "first_wb_data": first_state[-1], "final_wb_data": expected})
    return {**evidence, "load_latency_pair": list(LATENCY[phase]), "load_assembly_records": loads,
            "lsu_samples": [[cycle, *row] for cycle, row in samples.items()]}
