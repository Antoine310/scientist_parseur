"""Independent key sets before joining the alternative receipts or generating a new snapshot."""
from collections import Counter
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_ledger import keyed, require
from rtlprep.operator_lookup import encode
from scripts.h22_inputs import read


def reference(views: dict, snapshot: dict, controls: dict) -> dict:
    procs = keyed(snapshot["processes"])
    writes = {(o, s): p for (o, p), row in procs.items() if row["kind"] == "AlwaysComb"
              for s in row["writes"]}
    require(len(writes) == sum(len(r["writes"]) for r in procs.values()
                               if r["kind"] == "AlwaysComb"), "two owners")
    results = {(o, s): (status, why) for o, s, status, why in controls["rows"]}
    require(len(results) == len(controls["rows"]) and writes.keys() <= results.keys(), "control keys")
    old = {key for key, (state, _) in results.items() if state in ("guarded", "process_only")}
    gaps = writes.keys() - old
    written = keyed(views["written"]["items"])
    prior = keyed(views["delivery"]["items"])
    counts, records = Counter(), []
    for key in sorted(gaps):
        o, s = key
        state, why = results[key]
        require(state in ("partial", "refused"), "unexpected gap")
        if state == "refused":
            require(key in written and written[key]["previous"] == why == prior[key]["reason"],
                    "historical predecessor")
        else:
            require(prior[key]["status"] == "physical" and key not in written, "overlap")
        other = written[key]["status"] if key in written else "physical"
        counts[why + "/" + other] += 1
        records.append([o, writes[key], s, state, why, other])
    incomplete = {(o, writes[o, s]) for o, s in gaps}
    origins = {tuple(procs[k]["at"]) for k in incomplete}
    return dict(total=len(writes), verified=len(writes)-len(gaps), incomplete=len(incomplete),
                origins=len(origins), reasons=dict(counts), missing=records,
                keys_sha256=digest(sorted(writes)), old_sha256=digest(sorted(writes.keys() & old)))


if __name__ == "__main__":
    reports, root, stem, folder, target = sys.argv[1:]
    views, _, snapshot, controls = read(Path(reports), stem, Path(folder))
    result = reference(views, snapshot, controls)
    with Path(target).open("xb") as f:
        f.write(encode(result))
    print(stem, digest(result), result["reasons"])
