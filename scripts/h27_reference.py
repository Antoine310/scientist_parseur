"""Reconcile normalized H25 controls against the original upward AST walk and frozen H26 keys."""
from collections import defaultdict, Counter
from hashlib import sha256
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_ledger import require, keyed
from rtlprep.operator_lookup import encode
from rtlprep.write_context import write_view
from scripts.h19_oracle import panel
from scripts.h23_comb import PINS as H23
from scripts.h23_oracle import witness
from scripts.h24_lexical import pinned
from scripts.h24_relations import grade_blocks
from scripts.h25_controls import decode, INDEX
from scripts.h25_site_reference import frozen
from scripts.h26_reference import history


PINS = {
    "cv32e40p": ("adf1933798ae421df53a23b84143844f9621bbd3cb47d2dd74f75fd83d4a2c68",
                 "2ad37b4e580451a280afe50dd9229e28477c66cffa73ddfa82a6de4dd3426dee", 66, 2328, 48, 1),
    "cva6-rv64": ("3e25d3e7f9cba189cbd60d0fdef0607eb2c08851be619ac0758a5cf305a7753e",
                  "1bdc295b38739b3f0a4f31e3af19d801b40bd0a19319618831436c5d9e0295ad", 362, 5692, 250, 2),
}


def reference(reports, root, stem, folder):
    pin, last, count, size, refused, mismatches = PINS[stem]
    design, census, _, _ = panel(reports, root, stem)
    old = history(folder, stem)
    current = frozen(folder/"576.json", last)
    for k in ("configuration_id", "population_sha256"):
        require(old[k] == current[k] == census[k], "mixed populations")
    changes = keyed(current["changes"])
    parents = keyed([r for r in old["processes"] if r["kind"] == "AlwaysComb"])
    require(changes.keys() <= parents.keys(), "foreign changes")
    expected = witness(design, root, census, old)
    require(digest(expected) == H23[stem], "changed H23 paths")
    data = pinned(folder, stem, 565)
    view = write_view(data, pinned(folder, stem, 564))
    require(sha256(encode(view)).hexdigest() == pin, "changed H25 input")

    writes, actions, rows = [], {}, defaultdict(list)
    for owner, directory in view["groups"].items():
        for item in directory:
            anchor = dict(zip(INDEX, item, strict=True))
            key = owner, anchor["process"]
            proc = parents[key]
            f, line, col = proc["at"]
            require(anchor["file"] == census["files"][f] and anchor["process_at"] == [line, col]
                    and anchor["historical_compiler"] == proc["compiler"]
                    and anchor["first_refusal"] == proc["first_refusal"], "wrong parent")
            parts = view["details"][owner][str(anchor["slot"])]
            w, side = decode(owner, anchor, parts, f)
            writes.append(w)
            require(encode(actions.setdefault(key, side)) == encode(side), "different side actions")
            rows[key].append([w[1], *w[3:], [a[2:] for a in side]])
    score = grade_blocks(dict(rows=writes, actions=[a for group in actions.values() for a in group]), expected)
    require(len(rows) == count and len(writes) == size and rows.keys() == parents.keys(), "coverage")
    result = {}
    for block in data["blocks"]:
        key = owner, proc = block["instance"], block["slot"]
        p = parents[key]
        first, end = block["tokens"][0], block["tokens"][-1]
        f = block["file"]
        span = [[f, *first[:2]], [f, *end[:2]]]
        require(key not in result and p["at"] == span[0] and
                (p.get("span") == span or (p["source"] == "different_token_stream" and "span" not in p))
                and sorted(p["writes"]) == [r[0] for r in rows[key]], "foreign span or slots")
        status = [p["compiler"], p["first_refusal"]]
        update = status
        if key in changes:
            change = changes[key]
            require(change["initial_reason"] == status[1] and status[0] == "refused", "wrong reason")
            update = [change["status"], change.get("reason")]
        meta = dict(configuration=census["configuration_id"], instance=owner, process=proc,
                    file=census["files"][f], span=span, lexical=p["source"], H21=status, H26=update,
                    scope="syntax_only_not_execution")
        result[key] = dict(meta=meta, writes=rows[key])
    require(result.keys() == parents.keys() and sum(r["meta"]["H26"][0] == "refused"
            for r in result.values()) == refused and sum("span" not in p for p in parents.values()) == mismatches,
            "process balance")
    receipt = digest([result[key] for key in sorted(result)])
    return result, receipt, score, census["configuration"]["files"]


if __name__ == "__main__":
    reports, root, stem, folder = sys.argv[1:]
    blocks, pin, score, _ = reference(Path(reports), Path(root).resolve(), stem, Path(folder))
    print(stem, pin, score["writes"], Counter(r["meta"]["H26"][0] for r in blocks.values()))
