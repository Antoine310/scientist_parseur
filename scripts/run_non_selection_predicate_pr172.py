"""Replay the comparison-based scalar predicate contract."""

from rtlprep.non_selection_predicate_candidates import audit_predicates
from scripts.oracle_non_selection_predicates import verify
from scripts.run_non_selection_contract import main


if __name__ == "__main__":
    main(pr=172, stem="predicate", audit=audit_predicates, verify=verify, vectors=256, checks=768)
