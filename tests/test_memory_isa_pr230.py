import pytest

from scripts.oracle_memory_isa_pr230 import attributed_operations, verify


WORDS = (0x04000393, 0x0003A183, 0x0033A223, 0x6F)
LOG = "\n".join(("REF_STEP 00000100 04000393 00000104 00000000", "REF_LOAD 00000040 4 00000013",
                 "REF_STEP 00000104 0003a183 00000108 00000000", "REF_STORE 00000044 4 00000013",
                 "REF_STEP 00000108 0033a223 0000010c 00000000", "REF_STEP 0000010c 0000006f 0000010c 00000000"))


def test_memory_callback_requires_its_own_architectural_step():
    effects = attributed_operations(LOG, WORDS)
    assert [(r["pc"], r["kind"]) for r in effects] == [(0x104, "load"), (0x108, "store")]
    lines = LOG.splitlines()
    lines[1], lines[2] = lines[2], lines[1]
    with pytest.raises(ValueError):
        attributed_operations("\n".join(lines), WORDS)
    effects[-1]["pc"] = 0x104
    with pytest.raises(AssertionError):
        verify(LOG, WORDS, effects)
