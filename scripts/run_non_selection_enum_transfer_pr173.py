"""Replay nominally typed direct enum transfers with the independent oracle."""

from rtlprep.non_selection_enum_transfer_candidates import audit_enum_transfers
from scripts.oracle_non_selection_enum_transfers import verify
from scripts.run_non_selection_contract import main


if __name__ == "__main__":
    main(pr=173, stem="enum_transfer", audit=audit_enum_transfers, verify=verify, vectors=2, checks=8)
