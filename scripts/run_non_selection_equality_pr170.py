"""Replay exact binary equality candidates and independently check the results."""

from rtlprep.non_selection_equality_candidates import audit_equality
from scripts.oracle_non_selection_equality import verify
from scripts.run_non_selection_contract import main


if __name__ == "__main__":
    main(pr=170, stem="equality", audit=audit_equality, verify=verify, vectors=512, checks=2560)
