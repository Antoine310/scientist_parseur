"""Reconcile OBI response timing with EX and the divider transfer."""
from scripts.oracle_core_boot_pr203 import verify_transcript
from scripts.oracle_core_division_pr215 import parse_packets

WORDS = (0x04000393, 0x01300093, 0x00300113, 0x0013A023, 0x0220C1B3, 0x0033A223, 0x6F)
PROGRAMS = {"divider_response_next": WORDS, "divider_response_delayed": WORDS}
WAIT = {"divider_response_next": 1, "divider_response_delayed": 64}


def verify(log, name, words, stalled):
    if words != PROGRAMS[name]:
        raise ValueError(f"unrecognized firmware for {name}")
    return verify_response(log, words, stalled, WAIT[name],
                           [("store", 0x40, 19, 15), ("store", 0x44, 6, 15)])


def verify_response(log, words, stalled, delay, transactions):
    """Reconcile a single 19/3 division between the two stores of the experiment."""
    transcript, samples, packets = parse_packets(log)
    bus, wb, stores, responses = [], [], [], []
    for line in transcript:
        if line.startswith("CPU_DIV_WB "):
            _, cycle, wb_ready, ex_ready, response = line.split()
            wb.append(list(map(int, (cycle, wb_ready, ex_ready, response))))
        else:
            bus.append(line)
            if line.startswith("CPU_STORE "):
                stores.append(int(line.split()[1]))
            if line.startswith("CPU_DATA_RESPONSE "):
                responses.append(int(line.split()[1]))
    evidence = verify_transcript("\n".join(bus), words, stalled, data_response_delay=delay,
                                 data_transactions=transactions)
    packet, = packets
    result_cycle = packet["transfer_cycle"]
    assert packet["operation"] == 1 and packet["result"] == 6 and packet["divide_cycles"] == 31
    assert [row[0] for row in samples] == [row[0] for row in wb]
    assert all(ready_ex == 1 and ready_wb == (response or cycle > responses[0])
               for cycle, ready_wb, ready_ex, response in wb)
    assert all(sample[7] == 6 for sample in samples if sample[1] == 2)
    overlap = delay == 64 and not stalled
    if overlap:
        assert packet["start_cycle"] == stores[0] + 1 and result_cycle == responses[0]
        assert wb[-1] == [result_cycle, 1, 1, 1] and packet["backpressure_cycles"] == 31
    else:
        assert packet["start_cycle"] > responses[0] or (delay == 1 and not stalled)
        assert wb[-1] == [result_cycle, 1, 1, 0] and packet["backpressure_cycles"] == 0
    assert result_cycle < stores[1]
    return {**evidence, "samples": samples, "wb_samples": wb, "divider_packet": packet,
            "first_store_grant": stores[0], "first_store_response": responses[0],
            "signature_store_grant": stores[1], "response_latency": delay}
