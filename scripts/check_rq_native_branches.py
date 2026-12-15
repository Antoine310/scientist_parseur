from pathlib import Path
import sys

from rtlprep.native_branches import branch, FAMILIES
from scripts.check_rq_native_writes import check


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]), families=FAMILIES, describe=branch,
          schema="native_branch_spans_v1", expected={"cv32e40p": 1103, "cva6-rv64": 6445})
