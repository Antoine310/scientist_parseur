"""Replay binary enum muxes with a frozen independent corpus oracle."""

from rtlprep.non_selection_enum_mux_candidates import audit_enum_muxes
from scripts.oracle_non_selection_enum_muxes import verify
from scripts.run_non_selection_contract import main


if __name__ == "__main__":
    main(pr=175, stem="enum_mux", audit=audit_enum_muxes, verify=verify, vectors=4, checks=8)
