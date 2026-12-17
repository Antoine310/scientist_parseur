"""Replay the Q7 cases under the single-edge projection only."""
from pathlib import Path
import sys

from scripts.q7_transfer import run


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), single_edge=True)
