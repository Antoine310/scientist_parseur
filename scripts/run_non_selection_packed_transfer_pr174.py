"""Replay direct two-axis packed copies and fills."""

from rtlprep.non_selection_packed_transfer_candidates import audit_packed_transfers
from scripts.oracle_non_selection_packed_transfers import verify
from scripts.run_non_selection_contract import main


if __name__ == "__main__":
    main(pr=174, stem="packed_transfer", audit=audit_packed_transfers, verify=verify, vectors=64, checks=256)
