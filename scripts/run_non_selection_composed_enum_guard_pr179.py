"""Replay the remaining composed Boolean guards with nominal enum arms."""

from rtlprep.composed_enum_guard_candidates import audit_enum_guards
from scripts.oracle_non_selection_composed_enum_guards import verify
from scripts.run_non_selection_contract import main


if __name__ == "__main__":
    main(pr=179, stem="composed_enum_guard", audit=audit_enum_guards, verify=verify,
         vectors=8, checks=16, prior_contracts=range(157, 176))
