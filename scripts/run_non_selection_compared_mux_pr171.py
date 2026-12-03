"""Replay the comparison-guarded mux contract and its independent oracle."""

from rtlprep.non_selection_compared_mux_candidates import audit_compared_muxes
from scripts.oracle_non_selection_compared_mux import verify
from scripts.run_non_selection_contract import main


if __name__ == "__main__":
    main(pr=171, stem="compared_mux", audit=audit_compared_muxes, verify=verify, vectors=512, checks=1536)
