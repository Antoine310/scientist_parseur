"""Fixed public 7S keys. Never concatenate this file with model inputs."""
import argparse
import json
from pathlib import Path
import re

from scripts.oracle_evidence_representation import parse_json

HALT = "S:2826 T:1227 T:1407 C:257 T:1410 T:719"
COMMIT = "C:218 C:219 T:1395 T:721 F:405 F:406"
RETURN = "C:236 C:239 T:1395 T:721 F:389 F:390"
CLOCK = "S:2683 S:2684 S:2846 S:3033 F:419 F:435"
KEY = {
    "1a": (["halt_ctrl", "halt_i"], ["commit_stage_i"], "T:1410 T:719 T:1161"),
    "1b": (["halt_csr_ctrl", "halt_csr_o"], ["csr_regfile_i"], "T:1407 T:1227"),
    "2a": ([0, 1], ["fence_i_active_q"], "C:257 C:259"),
    "2b": ([1, 0], ["fence_i_active_q"], "C:257 C:259"),
    "3a": ([0, 260], ["halt_csr_ctrl", "halt_ctrl"], HALT+" "+COMMIT),
    "3b": ([1, 256], ["halt_csr_ctrl", "halt_ctrl"], HALT+" "+COMMIT),
    "4a": ([0, 512], ["epc_i"], RETURN+" C:218 C:219"),
    "4b": ([0, 768], ["trap_vector_base_i"], RETURN+" C:218 C:219 F:393 F:394"),
    "5a": ([1, 260, 0, 256], [0, 1], HALT+" "+COMMIT+" "+CLOCK+" S:2687 S:2688"),
    "5b": ([0, 260, 0, 260], [0, 0], HALT+" "+COMMIT+" "+CLOCK+" S:2680 S:2687"),
    "6a": ([0, None], [None], HALT+" "+COMMIT+" "+CLOCK),
    "6b": ([0, 512], [None], HALT+" "+RETURN+" "+CLOCK),
}


def grade(key, prompt, raw):
    answer, mechanism, evidence = KEY[key]
    available = set(re.findall(r"^([TCFS]:[1-9][0-9]*) ", prompt, re.M))
    expected = set(evidence.split())
    if not expected <= available:
        raise ValueError("incomplete prompt")
    try:
        row = parse_json(raw)
    except (ValueError, RecursionError):
        return {"status": "invalid_json"}
    if (type(row) is not dict or set(row) != {"answer", "mechanism", "citations"}
            or any(type(v) is not list for v in row.values())
            or any(v is not None and type(v) not in (int, str)
                   for k in ("answer", "mechanism") for v in row[k])
            or any(type(v) is not str for v in row["citations"])
            or len(set(row["citations"])) != len(row["citations"])):
        return {"status": "invalid_schema"}
    cited = set(row["citations"])
    correct = row["answer"] == answer
    witness = row["mechanism"] == mechanism
    valid = expected <= cited <= available
    return dict(status="scored", answer=correct, mechanism=witness,
                functional=correct and witness, citations=valid,
                joint=correct and witness and valid, missing=sorted(expected-cited),
                unavailable=sorted(cited-available), extra=sorted(cited-expected),
                abstained=[i for i, value in enumerate(row["answer"]) if value is None])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=KEY)
    parser.add_argument("message", type=Path)
    parser.add_argument("response", type=Path)
    args = parser.parse_args()
    print(json.dumps(grade(args.case, args.message.read_text(), args.response.read_text())))
