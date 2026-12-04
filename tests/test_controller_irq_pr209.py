import pytest

from scripts.oracle_controller_irq_pr209 import source_oracle


PACKAGE = """  parameter IRQ_MASK = 32'hFFFF0888;
  parameter int unsigned CSR_MEIX_BIT = 11;
  parameter int unsigned CSR_MSIX_BIT = 3;
  parameter int unsigned CSR_MTIX_BIT = 7;
"""


def test_source_oracle_distinguishes_mask_and_source_identifiers():
    source_oracle(PACKAGE)
    with pytest.raises(AssertionError):
        source_oracle(PACKAGE.replace("FFFF0888", "FFFF0880"))
    with pytest.raises(AssertionError):
        source_oracle(PACKAGE.replace("CSR_MTIX_BIT = 7", "CSR_MTIX_BIT = 3"))
