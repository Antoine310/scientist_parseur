"""Authorize one manual successor to the documented 7P HTTP 429."""
import json
import os
from pathlib import Path

from rtlprep.native_ledger import require

ORIGINAL = 49870322163
HEAD = "be225a3d0a6d1396fc2f0cdb5bbe10624e52cc47"
DIGEST = "sha256:7793860d3afd36f3e2d3d18825ef9326f876c7d80178077775f5eb1d91bb3901"
PREFIX = "RQ3-7P-"
RETRY = PREFIX + f"retry-{ORIGINAL}-"
MODE = "pilot-110592000-nUSD"


def verify(history: list, artifact: dict, current: int, sha: str) -> int:
    require(artifact["id"] == 17033267085 and artifact["workflow_run"]["id"] == ORIGINAL
            and not artifact["expired"] and artifact["digest"] == DIGEST, "incident archive drift")
    paid = [r for r in history if r["display_title"] not in (PREFIX+"check", RETRY+"check")]
    require(current > ORIGINAL and len(paid) == 2 and
            {r["id"] for r in paid} == {ORIGINAL, current}, "unexpected pilot history")
    for run in paid:
        require(run["actor"]["login"] == "Antoine310" and run["event"] == "workflow_dispatch"
                and run["head_branch"] == "main" and run["run_attempt"] == 1, "dispatch drift")
        if run["id"] == ORIGINAL:
            require(run["head_sha"] == HEAD and run["conclusion"] == "failure"
                    and run["display_title"] == PREFIX+MODE, "incident drift")
        else:
            require(run["head_sha"] == sha and run["status"] == "in_progress"
                    and run["display_title"] == RETRY+MODE, "retry drift")
    return current


if __name__ == "__main__":
    runs = [json.loads(line) for line in Path("history.jsonl").read_text().splitlines()]
    print(verify(runs, json.loads(Path("incident.json").read_text()),
                 int(os.environ["GITHUB_RUN_ID"]), os.environ["GITHUB_SHA"]))
