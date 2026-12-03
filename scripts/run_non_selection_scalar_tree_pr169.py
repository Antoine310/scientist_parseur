"""Replay the composed scalar Boolean contract against the independent bitset oracle."""

from rtlprep.non_selection_scalar_tree_candidates import audit_scalar_trees
from scripts.oracle_non_selection_scalar_trees import verify
from scripts.run_non_selection_contract import main


if __name__ == "__main__":
    main(pr=169, stem="scalar_tree", audit=audit_scalar_trees, verify=verify, vectors=16, checks=48)
