"""Public denominators. Private packages are not inputs to CI."""
from hashlib import sha256
import json
from pathlib import Path

from rtlprep.native_ledger import require
from scripts.verify_rq3_reserve import RECEIPT, parse_json

ROOT = RECEIPT.parent/"o8h"
PIN = "9fee1939372c4dc2b9ca2f2f9b966d46c563ae5f5c176584043eeed319d91c4f"


def summary(raw):
    require(sha256(raw).hexdigest() == PIN, "plan drift")
    plan = parse_json(raw)
    prior = parse_json(RECEIPT.read_bytes())
    require(prior["sha256"] == plan["legacy"], "7E commitment")
    result = {}
    for key, (families, variants) in plan["strata"].items():
        n = families*variants
        result[key] = dict(families=families, configurations=n,
                           questions=n*sum(plan["per_configuration"].values()),
                           abstentions=n*plan["per_configuration"]["underdetermined"],
                           transitions_per_simulator=n*16*2*2*16)
    require(all(result["7E"][k] == v for k, v in prior.items()
                if k not in ("sha256", "schema")), "7E population")
    return dict(plan=PIN, strata=result)


if __name__ == "__main__":
    print(json.dumps(summary((ROOT/"plan.json").read_bytes()), sort_keys=True))
