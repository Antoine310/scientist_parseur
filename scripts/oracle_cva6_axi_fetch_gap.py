"""Qualify configured pauses between accepted ROM beats of the #203 images."""
from functools import partial

from scripts.oracle_core_boot_pr203 import PROGRAMS
from scripts.oracle_cva6_boot_signature import verify as verify_boot

GAPS = (0, 3)


def verify(log, words, *, gap):
    return {**verify_boot(log, words, fetch_gap=gap), "fetch_gap": gap}


def profiles():
    return {
        f"{name}-fetchgap{gap}": (words, (f"+fetch_gap={gap}",), partial(verify, gap=gap))
        for name, words in PROGRAMS.items() for gap in GAPS
    }
