"""Pair observed transitions and compose a controlled second read edge."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.paired_effects import paired_effects


def analyze(data):
    raw = bytes.fromhex(data["trace"])
    require(len(raw) == 65536*3 and max(raw) < 16 and data["transitions"] == 65536
            and sha256(raw).hexdigest() == data["sha256"], "trace identity")
    observations = []
    for i in range(0, len(raw), 3):
        u, v, result = raw[i:i+3]
        # Fixed second input: fire only, hold capture, no inversion, data zero.
        read = 3*((u << 12) | (result << 8) | 1)
        observations.append((u, v, result, raw[read+2]))
    names = ["fire", "neg", "load", "wipe", "data0", "data1", "data2", "data3"]
    effects = paired_effects(observations, names)
    expected = [[0, 0, 30720, 0], [0, 30720, 14336, 0], [15360, 15360, 0, 15360],
                [30720, 30720, 0, 30720]] + [[8192, 8192, 0, 8192]]*4
    require([effects[k]["changed"] for k in names] == expected, "analytic contrast")
    return dict(trace=data["sha256"], outputs=["u", "v", "result", "next_result_composed"],
                effects=effects)


if __name__ == "__main__":
    path = Path(sys.argv[1])/"rq-o8-views/relay-sim.json"
    print(json.dumps(analyze(json.loads(path.read_bytes())), sort_keys=True))
