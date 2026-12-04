import pytest

from scripts.oracle_core_boot_pr203 import BOOT, PROGRAMS, execute, verify_transcript


def test_signature_changes_when_the_program_word_changes():
    assert execute(PROGRAMS["add_subtract_immediate"]) == [(64, 4, 15)]
    assert execute(PROGRAMS["change_addend"]) == [(64, 5, 15)]


def test_reference_model_enforces_x0_wrap_and_unsupported_instructions():
    addi_x0 = 0x00100013
    addi_negative_one = 0xFFF00093
    store_x1 = 0x00102023
    terminal = 0x0000006F
    assert execute((addi_x0, addi_negative_one, store_x1, terminal)) == [(0, 0xFFFFFFFF, 15)]
    with pytest.raises(ValueError, match="instruction outside"):
        execute((0xFFFFFFFF, terminal))
    with pytest.raises(ValueError, match="missing terminal"):
        execute((addi_negative_one,))


def test_bus_oracle_refuses_signature_and_response_disagreement():
    program = PROGRAMS["add_subtract_immediate"]
    transcript = ["CPU_RESET_RELEASE 1", "CPU_FETCH_ENABLE 2"]
    for i, word in enumerate(program):
        address = BOOT + 4 * i
        transcript.extend((f"CPU_IF_ACCEPT {i + 2} {address:x} {word:08x}",
                           f"CPU_IF_RESPONSE {i + 3} {address:x} {word:08x}"))
    transcript += ["CPU_STORE 7 40 4 f", "CPU_DATA_RESPONSE 8",
                   "CPU_STATE 5 0 1 1", "CPU_STATE 6 1 4 4", "CPU_STATE 7 4 5 5",
                   "CPU_STATE 8 5 5 5", "CPU_DONE 9"]
    content = "\n".join(transcript)
    assert verify_transcript(content, program, False)["store_signature"] == [[64, 4, 15]]
    for original, changed in (("STORE 7 40 4 f", "STORE 7 40 5 f"),
                              ("IF_RESPONSE 3 100", "IF_RESPONSE 4 100"),
                              ("STATE 7 4 5 5", "STATE 7 4 5 4")):
        with pytest.raises(AssertionError):
            verify_transcript(content.replace(original, changed), program, False)
