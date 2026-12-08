"""Read formal split-load witnesses from the harness and official DUT ports."""
from scripts.oracle_controller_formal_pr199 import witness_values
from scripts.oracle_core_split_latency_pr234 import assembled_value

TOP = "lsu_split_formal_pr235"
PROBE = "lsu_split_probe_pr235"
LABELS = ("word", "signed_half", "unsigned_half")
MUTANT = "first_byte_taken_from_second_response"


OFFSET_LABELS = {"word_offset_1", "word_offset_2", "word_offset_3", "signed_half_offset_3", "unsigned_half_offset_3"}


def witness(text, mutant=False, *, variant="serial"):
    overlap = variant != "serial"
    if overlap:
        top = TOP + "_" + variant
        scope = (top + "_mutant", "altered", "properties") if mutant else (top, "properties")
    else:
        scope = (TOP + "_mutant", "altered") if mutant else (TOP,)
    pins = ("clk", "rst_n", "req", "second", "grant", "response", "size", "sign_extension", "rdata", "obi_req",
            "lsu_value", "buffered", "pending", "saved_size", "saved_offset", "saved_sign", "saved_store")
    observed = (*pins, "advance", "phase", "profile", "waited", "first_word", "second_word")
    if variant == "offsets":
        observed += ("offset",)
    rows = witness_values(text, scope, (*observed, "expected") if mutant else observed)
    assert [{name: row[name] for name in pins} for row in rows] == witness_values(text, (*scope, "dut"), pins)
    nets = ("clk", "rst_n", "data_req_ex_i", "data_misaligned_ex_i", "data_gnt_i", "data_rvalid_i", "data_type_ex_i",
            "data_sign_ext_ex_i", "data_rdata_i", "data_req_o", "data_rdata_ex_o", "rdata_q", "cnt_q", "data_type_q",
            "rdata_offset_q", "data_sign_ext_q", "data_we_q")
    official = witness_values(text, (*scope, "dut", "dut"), nets)
    assert len(official) == len(rows)
    assert all(row[pin] == rtl[net] for row, rtl in zip(rows, official) for pin, net in zip(pins, nets))
    assert not rows[0]["rst_n"]
    if variant == "offsets":
        actual_address = witness_values(text, (*scope, "dut", "dut"), ("operand_a_ex_i", "addr_useincr_ex_i"))
        assert actual_address == [{"operand_a_ex_i": 0x40 + row["offset"], "addr_useincr_ex_i": 0} for row in rows]
    saw_first = False
    observed_wait = False
    overlapped = False
    for before, after in zip(rows, rows[1:]):
        if before["rst_n"] != after["rst_n"]:
            assert before["clk"] == after["clk"]
        rising = after["rst_n"] and before["rst_n"] and after["clk"] and not before["clk"]
        if not rising:
            continue
        if before["phase"] == 1 and before["response"]:
            assert before["rdata"] == after["buffered"] == before["first_word"]
            saw_first = True
            if before["grant"]:
                assert before["obi_req"] and before["pending"] == after["pending"] == 1
                assert after["phase"] == 3
                overlapped = True
        if before["phase"] == 3 and not before["response"]:
            assert before["buffered"] == after["buffered"] == before["first_word"]
            observed_wait = True
    finals = [r for r in rows if r["rst_n"] and r["phase"] == 3 and r["response"]]
    assert saw_first and finals and overlapped == overlap
    last = finals[-1]
    profile = last["profile"]
    first, second = last["first_word"], last["second_word"]
    width = 4 if profile == 0 else 2
    offset = last.get("offset", 3)
    assert offset in ((1, 2, 3) if profile == 0 else (3,))
    expected = assembled_value(first, second, width, profile == 1, offset=offset)
    assert last["rdata"] == second and last["buffered"] == first and last["lsu_value"] == expected
    if mutant:
        assert last["expected"] == assembled_value(second, second, width, profile == 1, offset=offset) != expected
    else:
        assert observed_wait and last["waited"]
        assert expected != 0 if profile == 0 else second & 128
    label = LABELS[profile] if variant != "offsets" else f"{LABELS[profile]}_offset_{offset}"
    return {"label": MUTANT if mutant else label, "first_word": first, "second_word": second,
            "lsu_value": expected, "monitor_value": last["expected"] if mutant else expected,
            **({"concurrent_grant_and_first_response": True} if overlap else {}),
            **({"offset": offset} if variant == "offsets" else {})}
